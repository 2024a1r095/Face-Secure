"""Step 3: Run the live recognition + liveness + alert system. Press Q to quit."""
import cv2, os, pickle, time, threading
import numpy as np
from datetime import datetime
import config
from common import create_detector, create_recognizer, detect_faces, embed
from logger import log_entry
from alerts import send_alert
from liveness import LivenessDetector

if not os.path.exists(config.ENCODINGS_FILE):
    raise SystemExit("No encodings found. Run register.py then encode.py first.")
with open(config.ENCODINGS_FILE, "rb") as f:
    data = pickle.load(f)
known = np.array(data["embeddings"]) if data["embeddings"] else np.empty((0, 128))
names = data["names"]
print(f"Loaded {len(names)} embeddings for {len(set(names))} people")

detector, recognizer = create_detector(), create_recognizer()
liveness = LivenessDetector()
os.makedirs(config.SNAPSHOT_DIR, exist_ok=True)

cam = cv2.VideoCapture(config.CAMERA_INDEX)
last_seen, last_alert = {}, 0
frame_no, results = 0, []

while True:
    ok, frame = cam.read()
    if not ok:
        break
    frame_no += 1

    if frame_no % 2 == 0:   # process every 2nd frame for speed
        results = []
        faces = detect_faces(detector, frame)
        if not len(faces):
            liveness.reset()

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        for face in faces:
            name, score = "Unknown", 0.0
            if len(known):
                sims = known @ embed(recognizer, frame, face)
                i = int(np.argmax(sims))
                score = float(sims[i])
                if score >= config.MATCH_THRESHOLD:
                    name = names[i]

            box = face[:4].astype(int)
            now = time.time()

            if name == "Unknown":
                liveness.reset()
                results.append(("Unknown", score, box, "unknown", 0.0, 0.0))
                if now - last_alert > config.ALERT_COOLDOWN:
                    path = os.path.join(config.SNAPSHOT_DIR, f"unknown_{datetime.now():%Y%m%d_%H%M%S}.jpg")
                    cv2.imwrite(path, frame)
                    log_entry("Unknown", "ALERT", path)
                    threading.Thread(target=send_alert, args=(path,), daemon=False).start()
                    last_alert = now
                continue

            # Known face matched -> verify blink liveness
            live_info = liveness.update(rgb_frame, name)
            state = live_info["status"]
            results.append((name, score, box, state, live_info["remaining"], live_info["ear"]))

            if state == "verified":
                if now - last_seen.get(name, 0) > config.LOG_COOLDOWN:
                    log_entry(name, "Authorized (Liveness Verified)")
                    last_seen[name] = now
                    print(f"[LOG] {name} verified & entered")
            elif state == "spoof":
                if now - last_alert > config.ALERT_COOLDOWN:
                    path = os.path.join(config.SNAPSHOT_DIR, f"spoof_{name}_{datetime.now():%Y%m%d_%H%M%S}.jpg")
                    cv2.imwrite(path, frame)
                    log_entry(name, "SPOOF ALERT", path)
                    threading.Thread(target=send_alert, args=(path,), daemon=False).start()
                    last_alert = now
                    print(f"[SPOOF] Liveness timeout for {name}")

    for name, score, (x, y, w, h), state, rem, ear in results:
        if state == "verified":
            color = (0, 200, 0)         # Green
            label = f"{name} {score:.2f} [VERIFIED]"
        elif state in ("spoof", "unknown"):
            color = (0, 0, 255)         # Red
            label = f"{name} [SPOOF ALERT]" if state == "spoof" else f"Unknown {score:.2f}"
        else:
            color = (0, 215, 255)       # Yellow
            label = f"{name} - Blink ({rem:.1f}s) EAR:{ear:.2f}"

        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.rectangle(frame, (x, y + h - 28), (x + w, y + h), color, cv2.FILLED)
        cv2.putText(frame, label, (x + 6, y + h - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0) if state not in ("spoof", "unknown") else (255, 255, 255), 2)

    cv2.putText(frame, "FaceSecure | Q to quit", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    cv2.imshow("FaceSecure", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

liveness.close()
cam.release()
cv2.destroyAllWindows()
