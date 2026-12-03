import time
import cv2
import config


class LivenessDetector:
    """
    Pure-OpenCV blink liveness detector (Python 3.14 compatible, no mediapipe needed).
    Uses OpenCV's built-in Haar face + eye-with-glasses cascades to detect
    an Open -> Closed -> Open blink transition inside the detected face region.
    """

    def __init__(self):
        haar_dir = cv2.data.haarcascades
        self.face_cascade = cv2.CascadeClassifier(
            haar_dir + "haarcascade_frontalface_default.xml"
        )
        self.eye_cascade = cv2.CascadeClassifier(
            haar_dir + "haarcascade_eye_tree_eyeglasses.xml"
        )
        self.reset()

    def reset(self):
        self.closed_frames = 0
        self.total_blinks = 0
        self.verified = False
        self.start_time = None
        self.active_name = None
        self.had_open_eyes = False

    def update(self, rgb_frame, candidate_name):
        """
        Returns dict:
          status: 'verified' | 'pending' | 'spoof'
          blinks: int
          ear: float (1.0 = eyes open, 0.0 = eyes closed)
          remaining: float
        """
        now = time.time()
        if self.active_name != candidate_name:
            self.reset()
            self.active_name = candidate_name
            self.start_time = now

        if self.verified:
            return {
                "status": "verified",
                "blinks": self.total_blinks,
                "ear": 1.0,
                "remaining": 0.0,
            }

        gray = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2GRAY)
        gray = cv2.equalizeHist(gray)

        faces = self.face_cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80)
        )

        eyes_open = False
        if len(faces) > 0:
            # Take largest detected face
            x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
            # Restrict search to the upper half of the face (eye band)
            eye_roi = gray[y : y + int(h * 0.55), x : x + w]
            eyes = self.eye_cascade.detectMultiScale(
                eye_roi, scaleFactor=1.1, minNeighbors=4, minSize=(20, 20)
            )
            eyes_open = len(eyes) >= 1

        if eyes_open:
            if self.had_open_eyes and self.closed_frames >= config.BLINK_CONSEC_FRAMES:
                self.total_blinks += 1
            self.closed_frames = 0
            self.had_open_eyes = True
            eye_score = 1.0
        else:
            if self.had_open_eyes:
                self.closed_frames += 1
            eye_score = 0.0

        if self.total_blinks >= config.REQUIRED_BLINKS:
            self.verified = True
            return {
                "status": "verified",
                "blinks": self.total_blinks,
                "ear": eye_score,
                "remaining": 0.0,
            }

        elapsed = now - self.start_time
        if elapsed > config.LIVENESS_TIMEOUT_SEC:
            return {
                "status": "spoof",
                "blinks": self.total_blinks,
                "ear": eye_score,
                "remaining": 0.0,
            }

        return {
            "status": "pending",
            "blinks": self.total_blinks,
            "ear": eye_score,
            "remaining": max(0.0, config.LIVENESS_TIMEOUT_SEC - elapsed),
        }

    def close(self):
        pass
