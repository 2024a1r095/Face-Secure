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

st.set_page_config(page_title="FaceSecure Liveness", layout="centered")
st.title("FaceSecure: Face Recognition & Blink Liveness")

status_box = st.empty()

# 1. Auto-download .onnx models if missing on Streamlit Cloud
yunet_path = "models/face_detection_yunet_2023mar.onnx"
sface_path = "models/face_recognition_sface_2021dec.onnx"
if not os.path.exists(yunet_path) or not os.path.exists(sface_path):
    status_box.info("Step 1/3: Downloading YuNet & SFace models...")
    subprocess.run([sys.executable, "download_models.py"], check=True)

from common import create_detector, create_recognizer, detect_faces, embed
from liveness import LivenessDetector
from alerts import send_alert

status_box.info("Step 2/3: Reading encodings.pickle...")
with open(config.ENCODINGS_FILE, "rb") as f:
    data = pickle.load(f)
known = np.array(data["embeddings"]) if data["embeddings"] else np.empty((0, 128))
names = data["names"]

status_box.info("Step 3/3: Loading models into memory...")


@st.cache_resource
def load_models():
    return create_detector(), create_recognizer()


detector, recognizer = load_models()
os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
status_box.success(f"Ready — {len(names)} registered embeddings loaded.")

if "liveness" not in st.session_state:
    st.session_state.liveness = LivenessDetector()
if "last_alert" not in st.session_state:
    st.session_state.last_alert = 0.0

st.subheader("Camera Verification")
cam_file = st.camera_input("Take a snapshot to verify")

if cam_file is not None:
    file_bytes = np.asarray(bytearray(cam_file.read()), dtype=np.uint8)
    img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    rgb_frame = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    faces = detect_faces(detector, img)

    if not len(faces):
        st.session_state.liveness.reset()
        st.warning("No face detected in frame.")
    else:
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
                label = f"Unknown {score:.2f}"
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
                        st.session_state
