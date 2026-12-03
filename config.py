# ---------- FaceSecure configuration (Python 3.14 / OpenCV version) ----------
import os

YUNET_MODEL = "models/face_detection_yunet_2023mar.onnx"
SFACE_MODEL = "models/face_recognition_sface_2021dec.onnx"

ENCODINGS_FILE = "encodings.pickle"
KNOWN_DIR = "known_faces"
SNAPSHOT_DIR = "snapshots"
LOG_FILE = "logs/entry_log.csv"

CAMERA_INDEX = 0          # 0 = default webcam (or an RTSP/IP camera URL)
DETECT_SCORE = 0.8        # face detection confidence
MATCH_THRESHOLD = 0.40    # cosine similarity: HIGHER = stricter (0.363 is the model default)

LOG_COOLDOWN = 60         # seconds before the same person is logged again
ALERT_COOLDOWN = 30       # seconds between unknown-face alerts

# ---- Liveness / Blink Detection ----
EAR_THRESHOLD = 0.21
EAR_OPEN_THRESHOLD = 0.23
BLINK_CONSEC_FRAMES = 2
REQUIRED_BLINKS = 1
LIVENESS_TIMEOUT_SEC = 5.0

# ---- Telegram alerts ----
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
TELEGRAM_ENABLED = (
    os.getenv("TELEGRAM_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
    and bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)
)

# ---- Email alerts (optional) ----
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD", "")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER", "")
EMAIL_ENABLED = (
    os.getenv("EMAIL_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
    and bool(EMAIL_SENDER and EMAIL_APP_PASSWORD and EMAIL_RECEIVER)
)

# ---- Dashboard security (optional, recommended when exposing remotely) ----
DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "")
