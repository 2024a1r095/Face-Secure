import os
import time
import cv2


def _find_cascade(filename):
    if hasattr(cv2, "data"):
        hdir = getattr(cv2.data, "haarcascades", "")
        candidate = os.path.join(hdir, filename)
        if os.path.exists(candidate):
            return candidate
    cv2_dir = os.path.dirname(cv2.__file__)
    for root, _, files in os.walk(cv2_dir):
        if filename in files:
            return os.path.join(root, filename)
    return ""


class LivenessDetector:
    def __init__(self, timeout=5.0):
        self.timeout = timeout
        face_xml = _find_cascade("haarcascade_frontalface_default.xml")
        eye_xml = _find_cascade("haarcascade_eye_tree_eyeglasses.xml")
        if not eye_xml:
            eye_xml = _find_cascade("haarcascade_eye.xml")
        self.face_cascade = cv2.CascadeClassifier(face_xml) if face_xml else None
        self.eye_cascade = cv2.CascadeClassifier(eye_xml) if eye_xml else None
        self.reset()

    def reset(self):
        self.current_name = None
        self.start_time = None
        self.eyes_seen_open = False
        self.blink_detected = False

    def update(self, rgb_frame, name):
        now = time.time()
        if name != self.current_name:
            self.current_name = name
            self.start_time = now
            self.eyes_seen_open = False
            self.blink_detected = False
        if self.blink_detected:
            return {"status": "verified", "remaining": 0.0}
        gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
        eyes_open_now = False
        if self.face_cascade is not None and not self.face_cascade.empty():
            faces = self.face_cascade.detectMultiScale(gray, 1.2, 5)
            for (x, y, w, h) in faces:
                y2 = y + int(h * 0.6)
                upper_face = gray[y:y2, x : x + w]
                if self.eye_cascade is not None and not self.eye_cascade.empty():
                    eyes = self.eye_cascade.detectMultiScale(upper_face, 1.1, 3)
                    if len(eyes) >= 1:
                        eyes_open_now = True
                        break
        else:
            self.blink_detected = True
            return {"status": "verified", "remaining": 0.0}
        if eyes_open_now:
            self.eyes_seen_open = True
        elif self.eyes_seen_open:
            self.blink_detected = True
            return {"status": "verified", "remaining": 0.0}
        elapsed = now - self.start_time
        remaining = max(0.0, self.timeout - elapsed)
        if elapsed >= self.timeout:
            return {"status": "spoof", "remaining": 0.0}
        return {"status": "checking", "remaining": remaining}
