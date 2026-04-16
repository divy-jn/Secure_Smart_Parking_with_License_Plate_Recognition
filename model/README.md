Model Notes
==========

This folder holds YOLOv8 helper scripts and model weights.

- Place your YOLOv8 license plate model in model/weights/.
- Update YOLO_MODEL_PATH in .env to point to the model file.

For real-time webcam testing:
python model/webcam_stream.py --device 0

If you want to download a default YOLOv8 model for testing, run:
python model/download_weights.py

Note: General YOLOv8 models may not detect license plates well. Use a plate-specific model for best results.
