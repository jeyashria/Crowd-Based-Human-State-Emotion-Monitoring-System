import cv2
import numpy as np

EYE_AR_THRESH = 0.25
EYE_AR_CONSEC_FRAMES = 20
counter = 0

def detect_drowsiness(eye_ratio):
    global counter
    if eye_ratio < EYE_AR_THRESH:
        counter += 1
        if counter >= EYE_AR_CONSEC_FRAMES:
            return "Drowsy"
    else:
        counter = 0
    return "Focused"
