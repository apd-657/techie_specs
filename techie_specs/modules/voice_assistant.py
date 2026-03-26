# modules/voice_assistant.py
import queue, threading, json, os, time
import sounddevice as sd
import numpy as np
from vosk import Model, KaldiRecognizer
import pyttsx3
from core.config import CONFIG

class VoiceAssistant:
    def __init__(self):
        lang = CONFIG["LANGUAGE"]
        model_path = CONFIG["VOSK_MODEL_EN"] if lang == "en" else CONFIG["VOSK_MODEL_TA"]
        self.model = Model(model_path)
        self.recognizer = KaldiRecognizer(self.model, 16000)
        self.audio_queue = queue.Queue()
        self.listening = False
        self.callback = None

        # TTS engine
        self.tts = pyttsx3.init()
        self.tts.setProperty("rate", CONFIG["VOICE_RATE"])
        self.tts_lock = threading.Lock()

        # Start mic thread
        self._start_listening()

    def speak(self, text, priority=False):
        """Thread-safe TTS output"""
        def _speak():
            with self.tts_lock:
                print(f"[Voice OUT] {text}")
                self.tts.say(text)
                self.tts.runAndWait()
        t = threading.Thread(target=_speak, daemon=True)
        t.start()
        if priority:
            t.join()

    def _audio_callback(self, indata, frames, time_info, status):
        self.audio_queue.put(bytes(indata))

    def _start_listening(self):
        self.listening = True
        def listen_loop():
            with sd.RawInputStream(samplerate=16000, blocksize=8000,
                                   dtype="int16", channels=1,
                                   callback=self._audio_callback):
                while self.listening:
                    data = self.audio_queue.get()
                    if self.recognizer.AcceptWaveform(data):
                        result = json.loads(self.recognizer.Result())
                        text = result.get("text", "").lower().strip()
                        if text and self.callback:
                            self.callback(text)
        t = threading.Thread(target=listen_loop, daemon=True)
        t.start()

    def set_command_callback(self, fn):
        """Register a function that receives recognized speech"""
        self.callback = fn

    def check_sos(self, text):
        return any(word in text for word in CONFIG["SOS_TRIGGER_WORDS"])