"""Step 1: Register a person.  Usage: python register.py "Aman"
SPACE = capture photo, Q = quit. Take 8-10 photos (different angles/lighting)."""
import cv2, os, sys, config

if len(sys.argv) < 2:
    sys.exit('Usage: python register.py "PersonName"')

name = sys.argv[1]
folder = os.path.join(config.KNOWN_DIR, name)
os.makedirs(folder, exist_ok=True)
count = len(os.listdir(folder))

cam = cv2.VideoCapture(config.CAMERA_INDEX)
print("SPACE = capture | Q = quit")
while True:
    ok, frame = cam.read()
    if not ok:
        print("Camera not found"); break
    view = frame.copy()
    cv2.putText(view, f"{name}: {count} photos (SPACE=capture, Q=quit)", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.imshow("Register Face", view)
    key = cv2.waitKey(1) & 0xFF
    if key == ord(" "):
        count += 1
        cv2.imwrite(os.path.join(folder, f"{count}.jpg"), frame)
        print(f"Saved photo {count}")
    elif key == ord("q"):
        break
cam.release(); cv2.destroyAllWindows()
