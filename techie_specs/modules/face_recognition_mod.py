# modules/face_recognition_mod.py
import face_recognition
import pickle, os, cv2
import numpy as np
from core.config import CONFIG

class FaceRecognizer:
    def __init__(self):
        self.known_encodings = []
        self.known_names = []
        self.load_encodings()

    def load_encodings(self):
        path = CONFIG["FACE_ENCODINGS_FILE"]
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = pickle.load(f)
                self.known_encodings = data["encodings"]
                self.known_names = data["names"]
            print(f"[Face] Loaded {len(self.known_names)} known faces.")

    def add_face(self, name, image_path):
        """Add a new face dynamically from an image file"""
        img = face_recognition.load_image_file(image_path)
        encodings = face_recognition.face_encodings(img)
        if not encodings:
            return False, "No face detected in image"
        self.known_encodings.append(encodings[0])
        self.known_names.append(name)
        self._save_encodings()
        return True, f"Added {name} successfully"

    def add_face_from_frame(self, name, frame):
        """Add face directly from camera frame"""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        encodings = face_recognition.face_encodings(rgb)
        if not encodings:
            return False, "No face detected in frame"
        self.known_encodings.append(encodings[0])
        self.known_names.append(name)
        self._save_encodings()
        return True, f"Registered {name}"

    def _save_encodings(self):
        with open(CONFIG["FACE_ENCODINGS_FILE"], "wb") as f:
            pickle.dump({"encodings": self.known_encodings, "names": self.known_names}, f)

    def recognize(self, frame):
        """Returns list of (name, location) tuples"""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        small = cv2.resize(rgb, (0, 0), fx=0.5, fy=0.5)   # Speed optimization

        locations = face_recognition.face_locations(small, model="hog")
        encodings = face_recognition.face_encodings(small, locations)

        results = []
        for enc, loc in zip(encodings, locations):
            matches = face_recognition.compare_faces(
                self.known_encodings, enc, tolerance=CONFIG["FACE_TOLERANCE"]
            )
            name = "Unknown"
            if True in matches:
                distances = face_recognition.face_distance(self.known_encodings, enc)
                best = np.argmin(distances)
                if matches[best]:
                    name = self.known_names[best]

            # Scale location back up (we resized to 0.5)
            top, right, bottom, left = [v * 2 for v in loc]
            results.append({"name": name, "location": (top, right, bottom, left)})

        return results