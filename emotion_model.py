import os
import cv2
import numpy as np
from tensorflow.keras.models import load_model

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "emotion_model.h5")

model = load_model(MODEL_PATH, compile=False)

emotions = ["Angry", "Disgust", "Fear", "Happy", "Sad", "Surprise", "Neutral"]

def predict_emotion(face):
    # 1️⃣ Resize to MODEL EXPECTED SIZE
    face = cv2.resize(face, (64, 64))

    # 2️⃣ Convert to grayscale
    face = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)

    # 3️⃣ Normalize
    face = face / 255.0

    # 4️⃣ Reshape to (1, 64, 64, 1)
    face = face.reshape(1, 64, 64, 1)

    # 5️⃣ Predict
    preds = model.predict(face, verbose=0)
    return emotions[np.argmax(preds)]
