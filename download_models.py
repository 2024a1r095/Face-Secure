"""Step 0: Download the two AI model files (run once, needs internet)."""
import os, urllib.request

BASE = "https://github.com/opencv/opencv_zoo/raw/main/models"
FILES = {
    "models/face_detection_yunet_2023mar.onnx":
        f"{BASE}/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    "models/face_recognition_sface_2021dec.onnx":
        f"{BASE}/face_recognition_sface/face_recognition_sface_2021dec.onnx",
}
os.makedirs("models", exist_ok=True)
for path, url in FILES.items():
    if os.path.exists(path) and os.path.getsize(path) > 100_000:
        print("Already have", path); continue
    print("Downloading", path, "...")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(path, "wb") as f:
        f.write(r.read())
    size = os.path.getsize(path)
    print(f"  saved ({size/1024:.0f} KB)")
    if size < 100_000:
        print("  WARNING: file too small - download the file manually from the URL below:\n ", url)
print("Done.")
