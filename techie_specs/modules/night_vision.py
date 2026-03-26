# modules/night_vision.py
import cv2
import numpy as np
from core.config import CONFIG

class NightVisionEnhancer:
    def __init__(self):
        self.clahe = cv2.createCLAHE(
            clipLimit=CONFIG["CLAHE_CLIP"],
            tileGridSize=CONFIG["CLAHE_TILE"]
        )
        self.night_mode = False

    def get_brightness(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return np.mean(gray)

    def enhance(self, frame):
        brightness = self.get_brightness(frame)
        self.night_mode = brightness < CONFIG["BRIGHTNESS_THRESHOLD"]

        if not self.night_mode:
            return frame, False

        # Step 1: Convert to LAB color space
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)

        # Step 2: Apply CLAHE to L channel (luminance)
        l_enhanced = self.clahe.apply(l)

        # Step 3: Merge and convert back
        enhanced_lab = cv2.merge([l_enhanced, a, b])
        enhanced = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

        # Step 4: Gamma correction for low-light boost
        enhanced = self._gamma_correction(enhanced, gamma=1.8)

        # Step 5: Denoise
        enhanced = cv2.fastNlMeansDenoisingColored(enhanced, None, 6, 6, 7, 21)

        return enhanced, True   # (enhanced_frame, night_mode_active)

    def _gamma_correction(self, img, gamma=1.5):
        inv_gamma = 1.0 / gamma
        table = np.array([
            ((i / 255.0) ** inv_gamma) * 255
            for i in range(256)
        ]).astype("uint8")
        return cv2.LUT(img, table)

    def apply_ir_effect(self, frame):
        """Optional: green-tint IR-style overlay for visual indication"""
        green_tinted = frame.copy()
        green_tinted[:, :, 0] = 0  # remove blue
        green_tinted[:, :, 2] = 0  # remove red
        return cv2.addWeighted(frame, 0.3, green_tinted, 0.7, 0)