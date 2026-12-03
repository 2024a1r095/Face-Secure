import os, cv2, numpy as np
import config

def check_models():
    for p in (config.YUNET_MODEL, config.SFACE_MODEL):
        if not os.path.exists(p) or os.path.getsize(p) < 100_000:
            raise SystemExit("Model files missing. Run:  python download_models.py")

def create_detector():
    check_models()
    return cv2.FaceDetectorYN.create(config.YUNET_MODEL, "", (320, 320), config.DETECT_SCORE, 0.3, 5000)

def create_recognizer():
    check_models()
    return cv2.FaceRecognizerSF.create(config.SFACE_MODEL, "")

def detect_faces(detector, img):
    h, w = img.shape[:2]
    detector.setInputSize((w, h))
    _, faces = detector.detect(img)
    return [] if faces is None else faces

def embed(recognizer, img, face):
    aligned = recognizer.alignCrop(img, face)
    f = recognizer.feature(aligned).flatten()
    return f / np.linalg.norm(f)
