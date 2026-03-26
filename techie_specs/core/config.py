# core/config.py
import json, os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG = {
    # Camera
    "CAMERA_INDEX": 0,
    "FRAME_WIDTH": 640,
    "FRAME_HEIGHT": 480,
    "FPS_TARGET": 15,

    # Night vision
    "BRIGHTNESS_THRESHOLD": 80,   # auto-switch night mode below this
    "CLAHE_CLIP": 3.0,
    "CLAHE_TILE": (8, 8),

    # YOLO
    "YOLO_MODEL": os.path.join(BASE_DIR, "models", "yolov5n.pt"),
    "YOLO_CONF": 0.45,
    "YOLO_CLASSES_DANGEROUS": ["knife", "bear", "lion", "snake", "fire", "car", "motorcycle"],

    # Face recognition
    "FACE_ENCODINGS_FILE": os.path.join(BASE_DIR, "models", "face_encodings.pkl"),
    "KNOWN_FACES_DIR": os.path.join(BASE_DIR, "data", "known_faces"),
    "FACE_TOLERANCE": 0.55,

    # Voice
    "VOSK_MODEL_EN": os.path.join(BASE_DIR, "models", "vosk-model-small-en-us"),
    "VOSK_MODEL_TA": os.path.join(BASE_DIR, "models", "vosk-model-small-ta"),
    "LANGUAGE": "en",              # "en" or "ta"
    "VOICE_RATE": 150,

    # Emergency
    "CONTACTS_FILE": os.path.join(BASE_DIR, "data", "contacts.json"),
    "FALL_THRESHOLD": 2.5,         # G-force threshold
    "SOS_TRIGGER_WORDS": ["help", "emergency", "sos", "danger"],

    # Navigation
    "MAPS_DIR": os.path.join(BASE_DIR, "data", "offline_maps"),
    "ROUTE_CACHE": os.path.join(BASE_DIR, "data", "route_cache"),
    "GPS_DEVICE": "/dev/ttyUSB0",  # or "simulate" for testing

    # API
    "API_HOST": "0.0.0.0",
    "API_PORT": 8000,
}

def load_contacts():
    if os.path.exists(CONFIG["CONTACTS_FILE"]):
        with open(CONFIG["CONTACTS_FILE"]) as f:
            return json.load(f)
    return {"contacts": [{"name": "Emergency Contact", "phone": "+91XXXXXXXXXX"}]}

def save_contacts(contacts):
    with open(CONFIG["CONTACTS_FILE"], "w") as f:
        json.dump(contacts, f, indent=2)