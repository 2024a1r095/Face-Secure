import os
import pickle
import subprocess
import sys
import time
import threading
from datetime import datetime
import cv2
import numpy as np
import streamlit as st
import config

st.set_page_config(page_title="FaceSecure Liveness", layout="wide")
st.title("FaceSecure: Face Recognition & Blink Liveness")

status_box = st.empty()

yunet_path = "models/face_detection_yunet_2023mar.onnx"
sface_path = "models/face_recognition_sface_2021dec.onnx"
if not os.path.exists(yunet_path) or not os.path.exists(sface_path):
    status_box.info("Downloading YuNet & SFace models...")
    subprocess.run([sys.executable, "download_models.py"], check=True)

from common import create_detector, create_recognizer, detect_faces, embed
from liveness import LivenessDetector
from alerts import send_alert

with open(config.ENCODINGS_FILE, "rb") as f:
    data = pickle.load(f)
known = np.array(data["embeddings"]) if data["embeddings"] else np.empty((0, 128))
names = data["names"]


@st.cache_resource
def load_models():
    det = create_detector()
    if hasattr(det, "setScoreThreshold"):
        det.setScoreThreshold(0.6)
    return det, create_recognizer()


detector, recognizer = load_models()
os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
status_box.success(f"Ready ? {len(names)} registered embeddings loaded.")

if "liveness" not in st.session_state:
    st.session_state.liveness = LivenessDetector()
if "last_alert" not in st.session_state:
    st.session_state.last_alert = 0.0

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Capture Frame")
    cam_file = st.camera_input("Take a snapshot to verify")

with col2:
    st.subheader("2. Recognition & Liveness Output")
    if cam_file is None:
        st.info("Click 'Take Photo' on the left to analyze a frame.")
    else:
        file_bytes = np.asarray(bytearray(cam_file.read()), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        rgb_frame = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        faces = detect_faces(detector, img)

        if not len(faces):
            st.session_state.liveness.reset()
            st.error("0 faces detected. Improve lighting or move closer to the webcam.")
            st.image(rgb_frame, caption="Captured Frame (No Face Found)", use_container_width=True)
        else:
            st.success(f"Detected {len(faces)} face(s)!")
            for face in faces:
                name, score = "Unknown", 0.0
                if len(known):
                    sims = known @ embed(recognizer, img, face)
                    i = int(np.argmax(sims))
                    score = float(sims[i])
                    if score >= config.MATCH_THRESHOLD:
                        name = names[i]

                box = face[:4].astype(int)
                now = time.time()
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")

                if name == "Unknown":
                    st.session_state.liveness.reset()
                    color = (0, 0, 255)
                    label = f"Unknown ({score:.2f})"
                    if now - st.session_state.last_alert > config.ALERT_COOLDOWN:
                        path = os.path.join(config.SNAPSHOT_DIR, f"unknown_{ts}.jpg")
                        cv2.imwrite(path, img)
                        threading.Thread(target=send_alert, args=(path,), daemon=True).start()
                        st.session_state.last_alert = now
                else:
                    info = st.session_state.liveness.update(rgb_frame, name)
                    state = info["status"]
                    if state == "verified":
                        color = (0, 200, 0)
                        label = f"{name} {score:.2f} [VERIFIED]"
                    elif state == "spoof":
                        color = (0, 0, 255)
                        label = f"{name} [SPOOF ALERT]"
                        if now - st.session_state.last_alert > config.ALERT_COOLDOWN:
                            path = os.path.join(config.SNAPSHOT_DIR, f"spoof_{name}_{ts}.jpg")
                            cv2.imwrite(path, img)
                            threading.Thread(target=send_alert, args=(path,), daemon=True).start()
                            st.session_state.last_alert = now
                    else:
                        color = (0, 215, 255)
                        rem = info["remaining"]
                        label = f"{name} - Blink ({rem:.1f}s)"

                x, y, w, h = box
                cv2.rectangle(img, (x, y), (x + w, y + h), color, 2)
                cv2.rectangle(img, (x, y + h - 26), (x + w, y + h), color, cv2.FILLED)
                cv2.putText(img, label, (x + 5, y + h - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

            st.image(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), caption="Processed Result", use_container_width=True)
