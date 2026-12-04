import os
import pickle
import time
import threading
from datetime import datetime
import av
import cv2
import numpy as np
import streamlit as st
from streamlit_webrtc import webrtc_streamer, WebRtcMode
import config
from common import create_detector, create_recognizer, detect_faces, embed
from liveness import LivenessDetector
from alerts import send_alert

st.set_page_config(page_title="FaceSecure Liveness", layout="centered")
st.title("FaceSecure: Face Recognition & Blink Liveness")


@st.cache_resource
def load_assets():
    with open(config.ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)
    known_emb = np.array(data["embeddings"]) if data["embeddings"] else np.empty((0, 128))
    return create_detector(), create_recognizer(), known_emb, data["names"]


with st.spinner("Loading YuNet & SFace models..."):
    detector, recognizer, known, names = load_assets()

os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)
st.success(f"Models loaded ({len(names)} registered embeddings).")


class FaceSecureProcessor:
    def __init__(self):
        self.liveness = LivenessDetector()
        self.last_alert = 0.0
        self.frame_no = 0
        self.cached_boxes = []

    def recv(self, frame):
        img = frame.to_ndarray(format="bgr24")
        self.frame_no += 1

        if self.frame_no % 2 == 0:
            self.cached_boxes = []
            faces = detect_faces(detector, img)
            if not len(faces):
                self.liveness.reset()

            rgb_frame = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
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

                if name == "Unknown":
                    self.liveness.reset()
                    self.cached_boxes.append((box, (0, 0, 255), f"Unknown {score:.2f}"))
                    if now - self.last_alert > config.ALERT_COOLDOWN:
                        path = os.path.join(config.SNAPSHOT_DIR, f"unknown_{datetime.now():%Y%m%d_%H%M%S}.jpg")
                        cv2.imwrite(path, img)
                        threading.Thread(target=send_alert, args=(path,), daemon=True).start()
                        self.last_alert = now
                else:
                    info = self.liveness.update(rgb_frame, name)
                    state = info["status"]
                    if state == "verified":
                        self.cached_boxes.append((box, (0, 200, 0), f"{name} {score:.2f} [VERIFIED]"))
                    elif state == "spoof":
                        self.cached_boxes.append((box, (0, 0, 255), f"{name} [SPOOF ALERT]"))
                        if now - self.last_alert > config.ALERT_COOLDOWN:
                            path = os.path.join(config.SNAPSHOT_DIR, f"spoof_{name}_{datetime.now():%Y%m%d_%H%M%S}.jpg")
                            cv2.imwrite(path, img)
                            threading.Thread(target=send_alert, args=(path,), daemon=True).start()
                            self.last_alert = now
                    else:
                        self.cached_boxes.append(
                            (box, (0, 215, 255), f"{name} - Blink ({info['remaining']:.1f}s)")
                        )

        for (x, y, w, h), color, label in self.cached_boxes:
            cv2.rectangle(img, (x, y), (x + w, y + h), color, 2)
            cv2.rectangle(img, (x, y + h - 26), (x + w, y + h), color, cv2.FILLED)
            cv2.putText(img, label, (x + 5, y + h - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        return av.VideoFrame.from_ndarray(img, format="bgr24")


st.subheader("Live Webcam Stream")
webrtc_streamer(
    key="facesecure-live",
    mode=WebRtcMode.SENDRECV,
    rtc_configuration={"iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]},
    video_processor_factory=FaceSecureProcessor,
    media_stream_constraints={"video": True, "audio": False},
    async_processing=True,
)
