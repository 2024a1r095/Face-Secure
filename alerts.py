import requests, smtplib, ssl
from email.message import EmailMessage
from datetime import datetime
import config

def send_telegram(image_path, text):
    url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendPhoto"
    with open(image_path, "rb") as photo:
        r = requests.post(url, data={"chat_id": config.TELEGRAM_CHAT_ID, "caption": text},
                          files={"photo": photo}, timeout=15)
    print("Telegram:", r.status_code)

def send_email(image_path, text):
    msg = EmailMessage()
    msg["Subject"] = "FaceSecure ALERT: Unknown person detected"
    msg["From"], msg["To"] = config.EMAIL_SENDER, config.EMAIL_RECEIVER
    msg.set_content(text)
    with open(image_path, "rb") as f:
        msg.add_attachment(f.read(), maintype="image", subtype="jpeg", filename="unknown.jpg")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as s:
        s.login(config.EMAIL_SENDER, config.EMAIL_APP_PASSWORD)
        s.send_message(msg)
    print("Email sent")

def send_alert(image_path):
    text = f"ALERT: Unknown face detected at {datetime.now():%Y-%m-%d %H:%M:%S}"
    print(text)
    try:
        if config.TELEGRAM_ENABLED:
            send_telegram(image_path, text)
        if config.EMAIL_ENABLED:
            send_email(image_path, text)
    except Exception as e:
        print("Alert failed:", e)
