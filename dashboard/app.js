/* ═══════════════════════════════════════════════════════════
   SecurePark LPR — Parking Operations Console
   ═══════════════════════════════════════════════════════════ */

const API_BASE = window.location.origin;

// State
let authToken = null;
let apiKey = null;
let currentTab = "operations";
let refreshInterval = null;
let detectedPlate = "";
let cameraStream = null;
let recentItems = [];

// DOM helpers
const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

const loginView = $("#loginView");
const dashView = $("#dashboardView");
const loginBtn = $("#loginBtn");
const loginError = $("#loginError");
const logoutBtn = $("#logoutBtn");
const toastContainer = $("#toastContainer");
const loadingOverlay = $("#loadingOverlay");
const loadingText = $("#loadingText");

// ═══════════════════════════════════════════
//  AUTH
// ═══════════════════════════════════════════

function getHeaders() {
  const h = {};
  if (authToken) h["Authorization"] = `Bearer ${authToken}`;
  else if (apiKey) h["X-API-Key"] = apiKey;
  return h;
}

async function apiFetch(path, opts = {}) {
  const headers = { ...getHeaders(), ...(opts.headers || {}) };
  try {
    const r = await fetch(`${API_BASE}${path}`, { ...opts, headers });
    if (r.status === 401) { logout(); showToast("Session expired", "error"); return null; }
    return r;
  } catch { showToast("Network error", "error"); return null; }
}

loginBtn.addEventListener("click", async () => {
  const u = $("#loginUsername").value.trim();
  const p = $("#loginPassword").value.trim();
  loginError.textContent = "";
  if (!u || !p) { loginError.textContent = "Enter operator ID and password."; return; }
  loginBtn.disabled = true;
  loginBtn.querySelector("span").textContent = "Signing in…";
  try {
    const r = await fetch(`${API_BASE}/auth/token`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: u, password: p }),
    });
    if (!r.ok) { loginError.textContent = (await r.json().catch(() => ({}))).detail || "Invalid credentials."; return; }
    const d = await r.json();
    authToken = d.access_token;
    if ($("#rememberMe").checked) localStorage.setItem("authToken", authToken);
    openConsole(u);
  } catch { loginError.textContent = "Connection failed."; }
  finally { loginBtn.disabled = false; loginBtn.querySelector("span").textContent = "Sign In"; }
});

["loginUsername", "loginPassword"].forEach(id => {
  $(`#${id}`).addEventListener("keydown", e => { if (e.key === "Enter") loginBtn.click(); });
});

logoutBtn.addEventListener("click", logout);

function logout() {
  authToken = null; apiKey = null;
  localStorage.removeItem("authToken");
  if (refreshInterval) clearInterval(refreshInterval);
  stopCamera();
  loginView.classList.remove("hidden");
  dashView.classList.add("hidden");
  loginError.textContent = "";
}

function openConsole(username) {
  loginView.classList.add("hidden");
  dashView.classList.remove("hidden");
  $("#opName").textContent = username || "Operator";
  $("#opAvatar span").textContent = (username || "A")[0].toUpperCase();
  loadAll();
  startAutoRefresh();
  startClocks();
}

// Auto-login
(function() {
  const t = localStorage.getItem("authToken");
  if (t) { authToken = t; openConsole("admin"); }
  const k = new URLSearchParams(window.location.search).get("key");
  if (k) { apiKey = k; openConsole("API Key"); }
})();


// ═══════════════════════════════════════════
//  CLOCKS
// ═══════════════════════════════════════════

function startClocks() {
  updateClocks();
  setInterval(updateClocks, 1000);
}

function updateClocks() {
  const now = new Date();
  const t = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const ts = now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const lc = $("#liveClock");
  const sc = $("#shiftClock");
  if (lc) lc.textContent = t;
  if (sc) sc.textContent = ts;
}


// ═══════════════════════════════════════════
//  SIDEBAR NAV
// ═══════════════════════════════════════════

$$(".sidebar-link").forEach(l => l.addEventListener("click", () => switchTab(l.dataset.tab)));
$("#menuToggle")?.addEventListener("click", () => $(".sidebar").classList.toggle("open"));

function switchTab(name) {
  currentTab = name;
  $$(".sidebar-link").forEach(l => l.classList.toggle("active", l.dataset.tab === name));
  $$(".tab-content").forEach(c => c.classList.remove("active"));
  const titles = { operations: "Vehicle Processing", parking: "Parking Status", iot: "IoT & Hardware", logs: "Activity Logs" };
  const ids = { operations: "#tabOperations", parking: "#tabParking", iot: "#tabIot", logs: "#tabLogs" };
  $(ids[name])?.classList.add("active");
  $("#pageTitle").textContent = titles[name] || "";
  $(".sidebar").classList.remove("open");
  if (name === "iot") loadIoT();
  if (name === "logs") loadLogs();
  if (name === "parking") { loadStats(); loadVehicles(); }
}


// ═══════════════════════════════════════════
//  TOAST / LOADING
// ═══════════════════════════════════════════

function showToast(msg, type = "info") {
  const t = document.createElement("div");
  t.className = `toast toast-${type}`;
  t.textContent = msg;
  toastContainer.appendChild(t);
  setTimeout(() => { t.classList.add("toast-exit"); setTimeout(() => t.remove(), 300); }, 3500);
}

function showLoading(t = "Processing…") { loadingText.textContent = t; loadingOverlay.classList.remove("hidden"); }
function hideLoading() { loadingOverlay.classList.add("hidden"); }


// ═══════════════════════════════════════════
//  CAMERA (WebRTC)
// ═══════════════════════════════════════════

const video = $("#cameraFeed");
const canvas = $("#cameraCanvas");
const cameraOffMsg = $("#cameraOffMsg");
const camStatusBar = $("#camStatusBar");
const camStatusText = $("#camStatusText");
const camResolution = $("#camResolution");
const captureBtn = $("#captureBtn");
const startCameraBtn = $("#startCameraBtn");
const stopCameraBtn = $("#stopCameraBtn");
const cameraSelect = $("#cameraSelect");
const capturePreview = $("#capturePreview");
const capturedImg = $("#capturedImg");

// Enumerate cameras
async function enumerateCameras() {
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    const cams = devices.filter(d => d.kind === "videoinput");
    cameraSelect.innerHTML = cams.length
      ? cams.map((c, i) => `<option value="${c.deviceId}">${c.label || `Camera ${i + 1}`}</option>`).join("")
      : `<option value="">No cameras found</option>`;
  } catch {
    cameraSelect.innerHTML = `<option value="">Camera access denied</option>`;
  }
}

async function startCamera(deviceId) {
  try {
    stopCamera();
    const constraints = { video: deviceId ? { deviceId: { exact: deviceId } } : { facingMode: "environment" }, audio: false };
    cameraStream = await navigator.mediaDevices.getUserMedia(constraints);
    video.srcObject = cameraStream;
    await video.play();

    cameraOffMsg.classList.add("hidden");
    camStatusBar.classList.add("live");
    camStatusText.textContent = "LIVE";
    captureBtn.disabled = false;
    stopCameraBtn.disabled = false;

    // Get resolution after a brief delay
    setTimeout(() => {
      const track = cameraStream.getVideoTracks()[0];
      if (track) {
        const s = track.getSettings();
        camResolution.textContent = `${s.width || "?"}×${s.height || "?"}`;
      }
    }, 500);

    enumerateCameras();
    showToast("Camera started", "success");
  } catch (err) {
    showToast("Camera access denied or not available", "error");
    console.error("Camera error:", err);
  }
}

function stopCamera() {
  if (cameraStream) {
    cameraStream.getTracks().forEach(t => t.stop());
    cameraStream = null;
  }
  video.srcObject = null;
  cameraOffMsg.classList.remove("hidden");
  camStatusBar.classList.remove("live");
  camStatusText.textContent = "Offline";
  camResolution.textContent = "";
  captureBtn.disabled = true;
  stopCameraBtn.disabled = true;
}

function captureFrame() {
  if (!cameraStream) return null;
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(video, 0, 0);

  // Flash effect
  captureBtn.classList.add("capturing");
  setTimeout(() => captureBtn.classList.remove("capturing"), 300);

  return canvas.toDataURL("image/jpeg", 0.92);
}

startCameraBtn?.addEventListener("click", () => startCamera(cameraSelect.value || undefined));
stopCameraBtn?.addEventListener("click", stopCamera);
cameraSelect?.addEventListener("change", () => { if (cameraStream) startCamera(cameraSelect.value); });

captureBtn?.addEventListener("click", () => {
  const dataUrl = captureFrame();
  if (!dataUrl) return;
  capturedImg.src = dataUrl;
  capturePreview.classList.remove("hidden");
});

// Detect from captured frame
$("#detectCaptureBtn")?.addEventListener("click", async () => {
  const dataUrl = capturedImg.src;
  if (!dataUrl) return;
  await detectFromDataUrl(dataUrl);
});

$("#discardCaptureBtn")?.addEventListener("click", () => {
  capturePreview.classList.add("hidden");
  capturedImg.src = "";
});

// Panel tab switch (camera / upload)
$$(".ptab").forEach(t => t.addEventListener("click", () => {
  $$(".ptab").forEach(x => x.classList.remove("active"));
  t.classList.add("active");
  const src = t.dataset.source;
  if (src === "camera") { $("#cameraPanel").classList.remove("hidden"); $("#uploadPanel").classList.add("hidden"); }
  else { $("#cameraPanel").classList.add("hidden"); $("#uploadPanel").classList.remove("hidden"); }
}));

// Initialize camera enumeration
enumerateCameras();


// ═══════════════════════════════════════════
//  UPLOAD
// ═══════════════════════════════════════════

const uploadZone = $("#uploadZone");
const uploadFileInput = $("#uploadFileInput");
const uploadPreview = $("#uploadPreview");
const uploadedImg = $("#uploadedImg");
let uploadFile = null;

$("#browseBtn")?.addEventListener("click", e => { e.stopPropagation(); uploadFileInput.click(); });
uploadZone?.addEventListener("click", () => uploadFileInput.click());
uploadZone?.addEventListener("dragover", e => { e.preventDefault(); uploadZone.classList.add("drag-over"); });
uploadZone?.addEventListener("dragleave", () => uploadZone.classList.remove("drag-over"));
uploadZone?.addEventListener("drop", e => {
  e.preventDefault(); uploadZone.classList.remove("drag-over");
  if (e.dataTransfer.files.length) { uploadFile = e.dataTransfer.files[0]; showUploadPreview(uploadFile); }
});
uploadFileInput?.addEventListener("change", () => {
  if (uploadFileInput.files.length) { uploadFile = uploadFileInput.files[0]; showUploadPreview(uploadFile); }
});

function showUploadPreview(file) {
  const r = new FileReader();
  r.onload = e => {
    uploadedImg.src = e.target.result;
    uploadPreview.classList.remove("hidden");
    uploadZone.classList.add("hidden");
  };
  r.readAsDataURL(file);
}

$("#clearUploadBtn")?.addEventListener("click", () => {
  uploadFile = null;
  uploadPreview.classList.add("hidden");
  uploadZone.classList.remove("hidden");
  uploadFileInput.value = "";
});

// Detect from uploaded file
$("#detectUploadBtn")?.addEventListener("click", async () => {
  if (!uploadFile) return;
  showLoading("Analysing plate…");
  const fd = new FormData();
  fd.append("file", uploadFile);
  const r = await apiFetch("/upload-detect", { method: "POST", body: fd });
  hideLoading();
  if (!r || !r.ok) { showToast("Detection failed", "error"); return; }
  const d = await r.json();
  showDetectionResult(d);
});


// ═══════════════════════════════════════════
//  DETECTION (shared)
// ═══════════════════════════════════════════

async function detectFromDataUrl(dataUrl) {
  showLoading("Analysing plate…");
  // Convert data URL to blob
  const resp = await fetch(dataUrl);
  const blob = await resp.blob();
  const fd = new FormData();
  fd.append("file", blob, "capture.jpg");
  const r = await apiFetch("/upload-detect", { method: "POST", body: fd });
  hideLoading();
  if (!r || !r.ok) { showToast("Detection failed", "error"); return; }
  const d = await r.json();
  showDetectionResult(d);
}

function showDetectionResult(data) {
  detectedPlate = data.plate_number || "";
  const idle = $("#resultIdle");
  const det = $("#resultDetected");

  if (detectedPlate) {
    idle.classList.add("hidden");
    det.classList.remove("hidden");
    $("#dpNumber").textContent = detectedPlate;
    $("#dpConf").textContent = `Confidence: ${(data.confidence * 100).toFixed(1)}%`;
    $("#actionEntryBtn").disabled = false;
    $("#actionExitBtn").disabled = false;
    showToast(`Plate detected: ${detectedPlate}`, "success");
  } else {
    idle.classList.remove("hidden");
    det.classList.add("hidden");
    $("#actionEntryBtn").disabled = true;
    $("#actionExitBtn").disabled = true;
    showToast("No plate detected", "error");
  }
}


// ═══════════════════════════════════════════
//  QUICK ACTIONS
// ═══════════════════════════════════════════

$("#actionEntryBtn")?.addEventListener("click", () => logPlate(detectedPlate, "entry"));
$("#actionExitBtn")?.addEventListener("click", () => logPlate(detectedPlate, "exit"));

// Manual plate
$("#manualEntryBtn")?.addEventListener("click", () => {
  const p = $("#manualPlate").value.trim();
  if (!p) { showToast("Enter a plate number", "error"); return; }
  logPlate(p, "entry");
});
$("#manualExitBtn")?.addEventListener("click", () => {
  const p = $("#manualPlate").value.trim();
  if (!p) { showToast("Enter a plate number", "error"); return; }
  logPlate(p, "exit");
});

async function logPlate(plate, action) {
  if (!plate) { showToast("No plate number", "error"); return; }
  const ep = action === "entry" ? "/entry" : "/exit";
  const r = await apiFetch(ep, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plate_number: plate }),
  });
  if (!r) return;
  if (r.ok) {
    showToast(`${action === "entry" ? "Entry" : "Exit"} logged: ${plate}`, "success");
    $("#manualPlate").value = "";
    addRecentItem(plate, action);
    loadStats();
    loadVehicles();
  } else {
    const d = await r.json().catch(() => ({}));
    showToast(d.detail || `${action} failed`, "error");
  }
}

// Gate control
$("#openGateBtn")?.addEventListener("click", () => {
  showToast("Gate opening… (simulated)", "info");
  const gs = $("#gateStatus span:last-child");
  if (gs) gs.textContent = "Opening…";
  setTimeout(() => { if (gs) gs.textContent = "Closed"; }, 3000);
});


// ═══════════════════════════════════════════
//  RECENT ACTIVITY FEED
// ═══════════════════════════════════════════

function addRecentItem(plate, action) {
  const now = new Date();
  recentItems.unshift({ plate, action, time: now });
  if (recentItems.length > 15) recentItems.pop();
  renderRecentFeed();
}

function renderRecentFeed() {
  const feed = $("#recentFeed");
  if (!recentItems.length) { feed.innerHTML = `<p class="feed-empty">No recent activity</p>`; return; }
  feed.innerHTML = recentItems.map(i => `
    <div class="feed-item">
      <span class="feed-dot ${i.action === "entry" ? "feed-dot-in" : "feed-dot-out"}"></span>
      <span class="feed-plate">${esc(i.plate)}</span>
      <span style="font-size:10px;color:var(--text-muted);">${i.action === "entry" ? "IN" : "OUT"}</span>
      <span class="feed-time">${i.time.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>
    </div>
  `).join("");
}


// ═══════════════════════════════════════════
//  DATA LOADING
// ═══════════════════════════════════════════

async function loadAll() {
  await Promise.all([loadStats(), loadVehicles(), loadLogs()]);
}

async function loadStats() {
  const r = await apiFetch("/stats");
  if (!r || !r.ok) return;
  const d = await r.json();

  // Quick stats bar
  const qsA = $("#qsAvail"); if (qsA) qsA.textContent = d.available;
  const qsO = $("#qsOccupied"); if (qsO) qsO.textContent = d.occupied;
  const qsR = $("#qsRevenue"); if (qsR) qsR.textContent = `$${d.today_revenue}`;

  // Parking status tab stats
  const sT = $("#statTotal"); if (sT) sT.textContent = d.total_spots;
  const sO = $("#statOcc"); if (sO) sO.textContent = d.occupied;
  const sA = $("#statAvail"); if (sA) sA.textContent = d.available;
  const sR = $("#statRev"); if (sR) sR.textContent = `$${d.today_revenue.toLocaleString()}`;
  const sE = $("#statEntries"); if (sE) sE.textContent = d.today_entries;
  const sX = $("#statExits"); if (sX) sX.textContent = d.today_exits;

  const bar = $("#occBar");
  if (bar) bar.style.width = `${d.occupancy_rate || 0}%`;
}

async function loadVehicles() {
  const r = await apiFetch("/vehicles");
  if (!r || !r.ok) return;
  const d = await r.json();
  const tb = $("#vehiclesBody");
  const vc = $("#vehicleCount");
  if (vc) vc.textContent = `${d.count} vehicle${d.count !== 1 ? "s" : ""}`;

  if (!d.items.length) { tb.innerHTML = `<tr class="empty-row"><td colspan="5">No active vehicles</td></tr>`; return; }
  tb.innerHTML = d.items.map(i => {
    const et = new Date(i.entry_time);
    const dur = fmtDur(et, new Date());
    return `<tr>
      <td><span style="font-family:'JetBrains Mono',monospace;font-weight:600;letter-spacing:0.04em;">${esc(i.plate_number || "—")}</span></td>
      <td>${et.toLocaleString()}</td>
      <td>${dur}</td>
      <td><span class="badge badge-in"><span class="pulse-dot pulse-green" style="width:5px;height:5px;"></span> IN</span></td>
      <td><button class="exit-log-btn" onclick="logPlate('${esc(i.plate_number)}','exit')">Log Exit</button></td>
    </tr>`;
  }).join("");
}

async function loadLogs() {
  const r = await apiFetch("/logs?limit=100");
  if (!r || !r.ok) return;
  const d = await r.json();
  const tb = $("#logsBody");
  if (!d.items.length) { tb.innerHTML = `<tr class="empty-row"><td colspan="6">No logs</td></tr>`; return; }
  tb.innerHTML = d.items.map(i => {
    const et = new Date(i.entry_time);
    const xt = i.exit_time ? new Date(i.exit_time) : null;
    const dur = xt ? fmtDur(et, xt) : "—";
    const badge = i.status === "IN"
      ? `<span class="badge badge-in"><span class="pulse-dot pulse-green" style="width:5px;height:5px;"></span> IN</span>`
      : `<span class="badge badge-out">OUT</span>`;
    return `<tr>
      <td>${i.id}</td>
      <td><span style="font-family:'JetBrains Mono',monospace;font-weight:600;letter-spacing:0.04em;">${esc(i.plate_number || "—")}</span></td>
      <td>${et.toLocaleString()}</td>
      <td>${xt ? xt.toLocaleString() : "—"}</td>
      <td>${dur}</td>
      <td>${badge}</td>
    </tr>`;
  }).join("");
}

// Search logs
$("#logSearch")?.addEventListener("input", function() {
  const t = this.value.toLowerCase();
  $$("#logsBody tr").forEach(r => {
    if (r.classList.contains("empty-row")) return;
    r.style.display = r.textContent.toLowerCase().includes(t) ? "" : "none";
  });
});

// Refresh buttons
$("#refreshVehiclesBtn")?.addEventListener("click", () => { loadVehicles(); loadStats(); showToast("Refreshed", "info"); });
$("#refreshLogsBtn")?.addEventListener("click", () => { loadLogs(); showToast("Refreshed", "info"); });

function startAutoRefresh() {
  if (refreshInterval) clearInterval(refreshInterval);
  refreshInterval = setInterval(() => { loadStats(); if (currentTab === "parking") loadVehicles(); }, 10000);
}


// ═══════════════════════════════════════════
//  IoT STATUS
// ═══════════════════════════════════════════

async function loadIoT() {
  const r = await apiFetch("/iot/status");
  if (!r || !r.ok) return;
  const d = await r.json();
  const g = $("#iotGrid");
  const gs = $("#gatewayStatus");

  gs.textContent = d.gateway_status === "operational" ? "Operational" : d.gateway_status;

  g.innerHTML = d.devices.map((dev, idx) => {
    const sc = `device-${dev.status}`;
    const badge = dev.status === "online" ? `<span class="badge badge-online">Online</span>`
      : dev.status === "offline" ? `<span class="badge badge-offline">Offline</span>`
      : `<span class="badge badge-warning">Warning</span>`;
    const pd = dev.status === "online" ? "pulse-green" : dev.status === "offline" ? "pulse-red" : "pulse-amber";
    const icon = dev.device_type === "camera"
      ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>`
      : dev.device_type === "gate"
      ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="3" y1="9" x2="21" y2="9"/><line x1="9" y1="21" x2="9" y2="9"/></svg>`
      : `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>`;
    const hb = dev.last_heartbeat ? new Date(dev.last_heartbeat).toLocaleTimeString() : "—";
    return `<div class="iot-device-card ${sc}" style="animation-delay:${idx * 0.06}s;">
      <div class="iot-device-header"><div class="iot-device-icon">${icon}</div>${badge}</div>
      <div class="iot-device-name">${esc(dev.device_name)}</div>
      <div class="iot-device-id">${esc(dev.device_id)}</div>
      <div class="iot-device-details">${esc(dev.details || "")}</div>
      <div class="iot-device-footer">
        <span><span class="pulse-dot ${pd}" style="width:5px;height:5px;"></span> ${hb}</span>
        <span class="connection-type">${esc(dev.connection_type)}</span>
      </div>
    </div>`;
  }).join("");
}

$("#refreshIotBtn")?.addEventListener("click", () => { loadIoT(); showToast("IoT refreshed", "info"); });


// ═══════════════════════════════════════════
//  UTILS
// ═══════════════════════════════════════════

function fmtDur(s, e) {
  const d = Math.floor((e - s) / 1000);
  if (d < 60) return `${d}s`;
  if (d < 3600) return `${Math.floor(d / 60)}m`;
  const h = Math.floor(d / 3600), m = Math.floor((d % 3600) / 60);
  return `${h}h ${m}m`;
}

function esc(s) {
  if (!s) return "";
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}
