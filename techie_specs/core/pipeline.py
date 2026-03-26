# core/pipeline.py
import cv2, threading, time, queue
import torch
from ultralytics import YOLO

from core.config import CONFIG
from modules.night_vision      import NightVisionEnhancer
from modules.face_recognition_mod import FaceRecognizer
from modules.voice_assistant   import VoiceAssistant
from modules.emergency         import EmergencySystem
from modules.navigation        import OfflineNavigator
from modules.environment       import EnvironmentAnalyzer

class TechieSpecsPipeline:
    def __init__(self):
        print("[System] Initializing TECHIE SPECS...")

        # Load YOLO
        self.yolo = YOLO(CONFIG["YOLO_MODEL"])
        self.yolo.fuse()   # Faster inference

        # Modules
        self.night = NightVisionEnhancer()
        self.voice = VoiceAssistant()
        self.faces = FaceRecognizer()
        self.emergency = EmergencySystem(self.voice)
        self.navigator = OfflineNavigator(self.voice)
        self.env = EnvironmentAnalyzer(self.voice)

        # Queues for thread communication
        self.frame_queue  = queue.Queue(maxsize=2)
        self.result_queue = queue.Queue(maxsize=2)

        # State
        self.running = False
        self.last_face_announce = {}   # name -> time
        self.face_announce_cooldown = 8  # seconds

        # Register voice command handler
        self.voice.set_command_callback(self._on_voice_command)

        print("[System] All modules loaded. Ready.")
        self.voice.speak("Techie Specs is ready.")

    def _on_voice_command(self, text):
        print(f"[Voice IN] {text}")

        if self.voice.check_sos(text):
            self.emergency.trigger_sos(f"Voice command: {text}")

        elif "navigate" in text or "go to" in text:
            # Parse destination from text
            self.voice.speak("Navigation mode activated. Please provide destination coordinates via app.")

        elif "night mode" in text:
            self.voice.speak(
                f"Night mode is {'on' if self.night.night_mode else 'off'}."
            )

        elif "add face" in text:
            self.voice.speak("Please look at the camera. Say the name of the person.")

        elif "stop" in text:
            self.voice.speak("Stopping system.")
            self.running = False

    def _capture_thread(self):
        cap = cv2.VideoCapture(CONFIG["CAMERA_INDEX"])
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CONFIG["FRAME_WIDTH"])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG["FRAME_HEIGHT"])
        cap.set(cv2.CAP_PROP_FPS,          CONFIG["FPS_TARGET"])

        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
            if not self.frame_queue.full():
                self.frame_queue.put(frame)

        cap.release()

    def _inference_thread(self):
        while self.running:
            if self.frame_queue.empty():
                time.sleep(0.01)
                continue

            frame = self.frame_queue.get()

            # 1. Night vision enhancement
            enhanced, night_active = self.night.enhance(frame)

            # 2. YOLO detection
            results = self.yolo(enhanced, conf=CONFIG["YOLO_CONF"], verbose=False)
            detections = []
            for r in results:
                for box in r.boxes:
                    label = self.yolo.names[int(box.cls)]
                    conf  = float(box.conf)
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    detections.append({
                        "label": label, "confidence": conf,
                        "bbox": [x1, y1, x2, y2]
                    })

            # 3. Face recognition (every 3rd frame to save compute)
            face_results = []
            if hasattr(self, "_frame_count") and self._frame_count % 3 == 0:
                face_results = self.faces.recognize(enhanced)
                self._announce_faces(face_results)
            if not hasattr(self, "_frame_count"):
                self._frame_count = 0
            self._frame_count += 1

            # 4. Environment analysis
            self.env.analyze(detections)

            # 5. Draw and push result
            annotated = self._draw_results(enhanced, detections, face_results, night_active)

            if not self.result_queue.full():
                self.result_queue.put((annotated, detections, face_results))

    def _announce_faces(self, face_results):
        now = time.time()
        for face in face_results:
            name = face["name"]
            if name == "Unknown":
                continue
            last = self.last_face_announce.get(name, 0)
            if now - last > self.face_announce_cooldown:
                self.voice.speak(f"{name} is in front of you.")
                self.last_face_announce[name] = now

    def _draw_results(self, frame, detections, faces, night_active):
        out = frame.copy()
        if night_active:
            cv2.putText(out, "NIGHT MODE", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            color = (0, 0, 255) if det["label"] in DANGER_CLASSES else (0, 255, 0)
            cv2.rectangle(out, (x1, y1), (x2, y2), color, 2)
            cv2.putText(out, f"{det['label']} {det['confidence']:.2f}",
                        (x1, y1 - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        for face in faces:
            t, r, b, l = face["location"]
            cv2.rectangle(out, (l, t), (r, b), (255, 165, 0), 2)
            cv2.putText(out, face["name"], (l, t - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 165, 0), 2)

        return out

    def run(self):
        self.running = True
        t1 = threading.Thread(target=self._capture_thread, daemon=True)
        t2 = threading.Thread(target=self._inference_thread, daemon=True)
        t1.start()
        t2.start()

        while self.running:
            if not self.result_queue.empty():
                frame, dets, faces = self.result_queue.get()
                cv2.imshow("TECHIE SPECS", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                self.running = False

        cv2.destroyAllWindows()