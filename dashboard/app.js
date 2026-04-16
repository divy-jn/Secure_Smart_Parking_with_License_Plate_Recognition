const apiKeyInput = document.getElementById("apiKey");
const saveKeyButton = document.getElementById("saveKey");
const entryForm = document.getElementById("entryForm");
const exitForm = document.getElementById("exitForm");
const detectForm = document.getElementById("detectForm");
const detectResult = document.getElementById("detectResult");
const statusMessage = document.getElementById("statusMessage");
const vehiclesTable = document.getElementById("vehiclesTable");
const logsTable = document.getElementById("logsTable");

apiKeyInput.value = localStorage.getItem("apiKey") || "";

saveKeyButton.addEventListener("click", () => {
  localStorage.setItem("apiKey", apiKeyInput.value.trim());
  setStatus("API key saved.");
});

function setStatus(message) {
  statusMessage.textContent = message;
}

async function apiFetch(path, options = {}) {
  const headers = options.headers || {};
  const apiKey = apiKeyInput.value.trim();
  if (apiKey) {
    headers["X-API-Key"] = apiKey;
  }
  return fetch(path, { ...options, headers });
}

function buildTable(items) {
  if (!items.length) {
    return "<div class=\"result\">No records found.</div>";
  }
  const header = `
    <div class="table-row table-header">
      <div>Plate</div>
      <div>Entry</div>
      <div>Exit</div>
      <div>Status</div>
    </div>
  `;
  const rows = items
    .map(
      (item) => `
        <div class="table-row">
          <div>${item.plate_number || ""}</div>
          <div>${new Date(item.entry_time).toLocaleString()}</div>
          <div>${item.exit_time ? new Date(item.exit_time).toLocaleString() : "-"}</div>
          <div>${item.status}</div>
        </div>
      `
    )
    .join("");
  return header + rows;
}

async function loadVehicles() {
  const response = await apiFetch("/vehicles");
  if (!response.ok) {
    setStatus("Failed to load vehicles.");
    return;
  }
  const data = await response.json();
  vehiclesTable.innerHTML = buildTable(data.items || []);
}

async function loadLogs() {
  const response = await apiFetch("/logs");
  if (!response.ok) {
    setStatus("Failed to load logs.");
    return;
  }
  const data = await response.json();
  logsTable.innerHTML = buildTable(data.items || []);
}

entryForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const plate = document.getElementById("entryPlate").value.trim();
  if (!plate) {
    setStatus("Enter a plate number.");
    return;
  }
  const response = await apiFetch("/entry", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plate_number: plate }),
  });
  if (!response.ok) {
    setStatus("Entry failed.");
    return;
  }
  setStatus("Entry logged.");
  entryForm.reset();
  await loadVehicles();
  await loadLogs();
});

exitForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const plate = document.getElementById("exitPlate").value.trim();
  if (!plate) {
    setStatus("Enter a plate number.");
    return;
  }
  const response = await apiFetch("/exit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ plate_number: plate }),
  });
  if (!response.ok) {
    setStatus("Exit failed.");
    return;
  }
  setStatus("Exit logged.");
  exitForm.reset();
  await loadVehicles();
  await loadLogs();
});

detectForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const fileInput = document.getElementById("detectFile");
  if (!fileInput.files.length) {
    setStatus("Choose an image file.");
    return;
  }
  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  const response = await apiFetch("/detect", {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    setStatus("Detection failed.");
    return;
  }
  const data = await response.json();
  detectResult.textContent = data.plate_number
    ? `Detected plate: ${data.plate_number}`
    : "No plate detected.";
  setStatus("Detection complete.");
});

async function init() {
  await loadVehicles();
  await loadLogs();
}

init();
