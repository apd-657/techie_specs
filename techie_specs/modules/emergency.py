# modules/emergency.py
import json, time, threading, os
import requests
from core.config import CONFIG, load_contacts

class EmergencySystem:
    def __init__(self, voice_assistant):
        self.va = voice_assistant
        self.contacts = load_contacts()
        self.triggered = False
        self.last_location = {"lat": 0.0, "lon": 0.0}
        self.cooldown = 60   # seconds between triggers

    def update_location(self, lat, lon):
        self.last_location = {"lat": lat, "lon": lon}

    def trigger_sos(self, reason="Manual trigger"):
        if self.triggered:
            return
        self.triggered = True
        self.va.speak("EMERGENCY ACTIVATED. Sending your location. Help is coming.", priority=True)

        lat = self.last_location["lat"]
        lon = self.last_location["lon"]
        maps_link = f"https://maps.google.com/?q={lat},{lon}"
        message = (
            f"EMERGENCY ALERT from TECHIE SPECS\n"
            f"Reason: {reason}\n"
            f"Location: {maps_link}\n"
            f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

        for contact in self.contacts.get("contacts", []):
            self._send_sms(contact["phone"], message)

        # Reset cooldown
        def reset():
            time.sleep(self.cooldown)
            self.triggered = False
        threading.Thread(target=reset, daemon=True).start()

    def _send_sms(self, phone, message):
        """Uses Twilio free tier — replace with your SID/token"""
        ACCOUNT_SID = os.environ.get("TWILIO_SID", "")
        AUTH_TOKEN  = os.environ.get("TWILIO_TOKEN", "")
        FROM_PHONE  = os.environ.get("TWILIO_FROM", "")

        if not ACCOUNT_SID:
            # Fallback: log to file when no API key
            with open("logs/emergency_log.txt", "a") as f:
                f.write(f"[SMS would send to {phone}]\n{message}\n---\n")
            print(f"[Emergency] SMS logged (no API key): {phone}")
            return

        try:
            url = f"https://api.twilio.com/2010-04-01/Accounts/{ACCOUNT_SID}/Messages.json"
            resp = requests.post(url, data={"From": FROM_PHONE, "To": phone, "Body": message},
                                 auth=(ACCOUNT_SID, AUTH_TOKEN), timeout=10)
            print(f"[Emergency] SMS sent to {phone}: {resp.status_code}")
        except Exception as e:
            print(f"[Emergency] SMS failed: {e}")

    def detect_fall(self, accel_data):
        """accel_data = (ax, ay, az) in G-force"""
        magnitude = (sum(v**2 for v in accel_data)) ** 0.5
        if magnitude > CONFIG["FALL_THRESHOLD"]:
            self.va.speak("Fall detected. Activating emergency protocol.")
            self.trigger_sos(reason="Fall detected")
            return True
        return False

    def simulate_fall(self):
        """For testing without physical accelerometer"""
        self.detect_fall((0, 0, 3.5))