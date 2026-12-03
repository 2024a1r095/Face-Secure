# FaceSecure - AI Face Recognition & Alert System (Python 3.14)

Uses OpenCV's YuNet (face detection) + SFace (face recognition). No dlib / cmake / C++ needed.

## Setup
    py -3.14 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python download_models.py

## Run
    python register.py "YourName"     # SPACE to capture 8-10 photos, Q to finish
    python encode.py
    python main.py

Or launch both the camera system and dashboard locally with `run_all.bat`.

## Free Remote Dashboard Access (Cloudflare Quick Tunnel)
To view the dashboard from your phone or another device over HTTPS for free:

1. Install Cloudflare Tunnel once:
       winget install --id Cloudflare.cloudflared -e
2. (Recommended) Set a dashboard password before exposing the public URL:
       $env:DASHBOARD_PASSWORD = "your-strong-password"
3. Start everything with `run_remote.bat` (or run `cloudflared tunnel --url http://localhost:8501` in another terminal) and open the printed `https://*.trycloudflare.com` URL.

## Telegram alerts
Create a bot with @BotFather and get your chat ID from @userinfobot. Copy
`.env.example` to `.env` (which is ignored by Git) and fill in your values:

    TELEGRAM_BOT_TOKEN=your-bot-token
    TELEGRAM_CHAT_ID=your-chat-id
    TELEGRAM_ENABLED=true

Or set those environment variables in PowerShell before starting the app.

Never put credentials in `config.py` or commit them. Telegram alerts are disabled
unless credentials are set and `TELEGRAM_ENABLED` is true. Email alerts can
likewise be configured with `EMAIL_SENDER`, `EMAIL_APP_PASSWORD`,
`EMAIL_RECEIVER`, and `EMAIL_ENABLED`.

Local face photos, biometric encodings, snapshots, logs, model files, virtual
environments, and environment files are excluded from Git.

## If download_models.py fails
Download these 2 files manually and put them in the models/ folder:
- https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx
- https://github.com/opencv/opencv_zoo/blob/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx
(open each link and click the download icon)

Tuning: MATCH_THRESHOLD in config.py (higher = stricter). Logs: logs/entry_log.csv
