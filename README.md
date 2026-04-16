aSecure Smart Parking with License Plate Recognition
===============================================

Overview
--------
This project demonstrates a secure, end-to-end smart parking system with webcam capture, YOLOv8 license plate detection, OCR extraction, SQLite logging, and a simulated IoT gate servo. The backend uses FastAPI with API key or JWT authentication and AES encryption for stored plate numbers.

Folder Structure
----------------
- backend/
  - app/
    - api/ (REST endpoints)
    - core/ (config, logging, security)
    - db/ (SQLite models and CRUD)
    - services/ (YOLOv8 + OCR pipeline)
    - utils/ (image preprocessing helpers)
- model/ (YOLOv8 usage helpers and demo scripts)
- iot/ (servo control simulation and Arduino hook)
- dashboard/ (HTML/JS UI)
- sample_data/ (sample images placeholder)
- data/ (SQLite database)
- logs/ (application logs)

Setup (Step-by-Step)
--------------------
1) Create and activate a virtual environment.
2) Install dependencies:
   pip install -r requirements.txt
3) Copy .env.example to .env and edit values.
4) Generate an AES key (required):
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
5) Put your YOLOv8 license plate model weights in model/weights/ and set YOLO_MODEL_PATH in .env.
6) If you want JWT tokens, set ADMIN_USER and ADMIN_PASSWORD in .env.

Run the Backend
---------------
- Start API server:
  uvicorn backend.app.main:app --reload
- Open dashboard:
  http://localhost:8000/dashboard

API Authentication
------------------
Use one of the following methods:
- API key header: X-API-Key: <API_KEY>
- JWT token (get token from /auth/token, then use Authorization: Bearer <token>)

To request a JWT:
  curl -X POST "http://localhost:8000/auth/token" -H "Content-Type: application/json" -d "{\"username\": \"admin\", \"password\": \"admin123\"}"

Example Requests
----------------
- Detect plate from image:
  curl -X POST "http://localhost:8000/detect" -H "X-API-Key: changeme" -F "file=@sample_data/your_image.jpg"
- Log entry (plate number):
  curl -X POST "http://localhost:8000/entry" -H "X-API-Key: changeme" -H "Content-Type: application/json" -d "{\"plate_number\": \"ABC1234\"}"
- Log exit (plate number):
  curl -X POST "http://localhost:8000/exit" -H "X-API-Key: changeme" -H "Content-Type: application/json" -d "{\"plate_number\": \"ABC1234\"}"
- List parked vehicles:
  curl -X GET "http://localhost:8000/vehicles" -H "X-API-Key: changeme"

Sample Test Workflow
--------------------
1) Place a test image in sample_data/.
2) Run the demo script:
   python model/demo_detect.py --image sample_data/your_image.jpg
3) Start the API and use /detect or /entry to process the same image.
4) Watch the dashboard update active vehicles and logs.

Webcam Capture
--------------
Run real-time detection from a webcam:
  python model/webcam_stream.py --device 0

If you do not have a plate-specific model yet, you can set DETECTOR_MODE=mock in .env to simulate detection.

How Modules Work
----------------
- backend/app/services/detection.py loads YOLOv8, finds the best plate box, crops it, and passes it to OCR.
- backend/app/services/ocr.py preprocesses the crop and extracts text using EasyOCR (or Tesseract if configured).
- backend/app/db/ stores encrypted plate numbers and timestamps in SQLite.
- iot/servo_controller.py simulates gate open/close or controls a real servo via Arduino if configured.
- dashboard/ uses simple fetch calls to display live parking status.

Commands to Run Locally
-----------------------
- Backend API:
  uvicorn backend.app.main:app --reload
- Demo detection on an image:
  python model/demo_detect.py --image sample_data/your_image.jpg
- Webcam detection:
  python model/webcam_stream.py --device 0
- Servo simulation test:
  python iot/servo_simulator.py

Notes
-----
- For best detection, use a license-plate-specific YOLOv8 model. The default path is a placeholder.
- If you do not have Arduino hardware, keep SERVO_MODE=mock in .env.
- If you want to use Tesseract, install the Tesseract binary on your system and set OCR_PROVIDER=tesseract.
- If you want Arduino control, install pyfirmata and set SERVO_MODE=arduino with ARDUINO_PORT.
- OCR accuracy improves with clear, front-facing plate images.
