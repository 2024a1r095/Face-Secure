"""Step 2: Convert registered photos into face embeddings. Run after register.py"""
import os, pickle, cv2
import config
from common import create_detector, create_recognizer, detect_faces, embed

detector, recognizer = create_detector(), create_recognizer()
embeddings, names = [], []

for person in sorted(os.listdir(config.KNOWN_DIR)):
    pdir = os.path.join(config.KNOWN_DIR, person)
    if not os.path.isdir(pdir):
        continue
    ok = 0
    for img_name in os.listdir(pdir):
        img = cv2.imread(os.path.join(pdir, img_name))
        if img is None:
            continue
        faces = detect_faces(detector, img)
        if len(faces) != 1:
            print(f"Skipped {person}/{img_name} (found {len(faces)} faces)")
            continue
        embeddings.append(embed(recognizer, img, faces[0]))
        names.append(person)
        ok += 1
    print(f"Encoded {person}: {ok} photos")

with open(config.ENCODINGS_FILE, "wb") as f:
    pickle.dump({"embeddings": embeddings, "names": names}, f)
print(f"Done. {len(embeddings)} embeddings saved.")
