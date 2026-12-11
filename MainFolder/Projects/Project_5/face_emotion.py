import base64
import numpy as np
import cv2
from deepface import DeepFace

# Load Haar cascade once (module level)
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
)

STRESS_TO_EXPECTED = {
    "Low":      {"happy", "neutral"},
    "Medium":   {"neutral"},
    "High":     {"neutral", "sad"},
    "Very High":{"sad", "fear"},
}

def decode_base64_image(encoded: str):
    """Remove data-URL header if present, decode to OpenCV frame."""
    if ',' in encoded:
        encoded = encoded.split(',')[1]
    nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
    return cv2.imdecode(nparr, cv2.IMREAD_COLOR)

def detect_emotion(frame):
    """Returns dict: {'emotion': str, 'scores': dict} or None."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    faces = face_cascade.detectMultiScale(
        gray, scaleFactor=1.1, minNeighbors=3, minSize=(30, 30)
    )
    if len(faces) == 0:
        return None
    (x, y, w, h) = faces[0]
    face_roi = frame[y:y+h, x:x+w]
    try:
        predictions = DeepFace.analyze(
            face_roi, actions=['emotion'], enforce_detection=False
        )
        return {
            "emotion": predictions[0]['dominant_emotion'],
            "scores": {k: round(float(v), 2) for k, v in predictions[0]['emotion'].items()}
        }
    except Exception:
        return None

def check_conflict(stress_level: str, face_emotion: str):
    """
    Compare self-reported stress vs face emotion.
    Returns (is_conflict: bool, message: str)
    """
    expected = STRESS_TO_EXPECTED.get(stress_level, {"neutral"})
    if face_emotion is None:
        return False, "No face detected. Please look at the camera."
    if face_emotion not in expected:
        return True, (
            f"⚠️ Conflict detected: You reported '{stress_level}' stress, "
            f"but your facial expression looks '{face_emotion}'. "
            f"Your words and expressions don't match — you may be masking how you truly feel."
        )
    return False, "✅ Your expression matches your self-report."