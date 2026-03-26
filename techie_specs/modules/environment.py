# modules/environment.py
from core.config import CONFIG

DANGER_CLASSES = {
    "staircase": "Stairs ahead. Move carefully.",
    "stairs":    "Stairs ahead. Move carefully.",
    "cliff":     "Danger: Possible drop ahead. Stop immediately.",
    "water":     "Water body detected nearby.",
    "river":     "Water body detected nearby.",
    "bear":      "Warning: Large animal detected. Do not approach.",
    "lion":      "Danger: Wild animal ahead. Move away slowly.",
    "snake":     "Warning: Snake detected nearby. Be careful.",
    "fire":      "Fire detected! Move away immediately.",
    "knife":     "Sharp object detected nearby.",
    "car":       "Vehicle approaching. Stay on footpath.",
    "motorcycle":"Vehicle approaching. Stay alert.",
    "bicycle":   "Bicycle nearby. Move aside.",
    "hole":      "Danger: Drop or hole ahead.",
}

OBSTACLE_CLASSES = [
    "person", "chair", "table", "bench", "bicycle", "car",
    "motorcycle", "bus", "truck", "traffic light", "stop sign",
    "potted plant", "suitcase", "backpack"
]

class EnvironmentAnalyzer:
    def __init__(self, voice_assistant):
        self.va = voice_assistant
        self.last_alerts = {}    # class -> timestamp, to avoid repeating
        self.alert_cooldown = 5  # seconds

    def analyze(self, detections):
        """detections = list of {label, confidence, bbox}"""
        alerts = []
        current_time = __import__("time").time()

        for det in detections:
            label = det["label"].lower()
            conf  = det["confidence"]

            if conf < 0.45:
                continue

            # Check danger classes
            if label in DANGER_CLASSES:
                last = self.last_alerts.get(label, 0)
                if current_time - last > self.alert_cooldown:
                    msg = DANGER_CLASSES[label]
                    alerts.append(msg)
                    self.va.speak(msg)
                    self.last_alerts[label] = current_time

            # Check obstacle proximity
            elif label in OBSTACLE_CLASSES:
                bbox = det.get("bbox", [0, 0, 0, 0])
                area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                frame_area = 640 * 480
                if area > frame_area * 0.15:   # Large = close
                    last = self.last_alerts.get(f"obstacle_{label}", 0)
                    if current_time - last > 3:
                        msg = f"{label.capitalize()} is close. Move carefully."
                        alerts.append(msg)
                        self.va.speak(msg)
                        self.last_alerts[f"obstacle_{label}"] = current_time

        return alerts