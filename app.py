import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import cv2
import threading
from collections import deque, Counter
from flask import Flask, render_template, request, redirect, url_for, session

from emotion_model import predict_emotion
from mongo_db import (
    store_user,
    get_all_users,
    store_emotion,
    validate_admin,
    add_admin,
    create_default_admin,
    users_col
)

# =========================
# APP SETUP
# =========================
app = Flask(__name__)
app.secret_key = "crowd_ai_secret"

camera_thread = None
camera_running = False
active_user = None        #  SINGLE SOURCE OF TRUTH
user_lock = threading.Lock()   #  THREAD SAFETY

# =========================
# HOME
# =========================
@app.route("/")
def home():
    return render_template("choose_login.html")

# =========================
# ADMIN LOGIN
# =========================
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    create_default_admin()

    if request.method == "POST":
        if validate_admin(
            request.form["username"],
            request.form["password"]
        ):
            session["admin"] = request.form["username"]
            return redirect(url_for("admin_dashboard"))

        return render_template("admin_login.html", error="Invalid credentials")

    return render_template("admin_login.html")

# =========================
# ADMIN DASHBOARD
# =========================
@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():
    if "admin" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        if "new_admin_username" in request.form:
            add_admin(
                request.form["new_admin_username"],
                request.form["new_admin_password"]
            )

        if "user_id" in request.form:
            store_user(
                request.form["user_id"],
                request.form["line_id"]
            )

        return redirect(url_for("admin_dashboard"))

    users = get_all_users()
    return render_template("admin_dashboard.html", users=users, admin=session["admin"])

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("home"))

# =========================
# USER LOGIN (FIXED)
# =========================
@app.route("/user/login", methods=["GET", "POST"])
def user_login():
    global active_user, camera_running

    if request.method == "POST":
        user_id = request.form["user_id"]

        user = users_col.find_one({"user_id": user_id})
        if not user:
            return render_template(
                "user_login.html",
                error="User not enrolled"
            )

        #  STOP CAMERA BEFORE SWITCHING USER
        camera_running = False

        with user_lock:
            active_user = user   # 🔑 ACTIVE USER SET

        session["user"] = user_id

        print("ACTIVE USER SET TO:", active_user["user_id"])

        return redirect(url_for("user_dashboard"))

    return render_template("user_login.html")

# =========================
# USER DASHBOARD
# =========================
@app.route("/user/dashboard")
def user_dashboard():
    global camera_thread, camera_running

    if "user" not in session:
        return redirect(url_for("user_login"))

    if not camera_running:
        camera_running = True
        camera_thread = threading.Thread(
    target=run_camera,
    args=(active_user.copy(),),  # 🔑 SNAPSHOT USER
    daemon=True
)

        camera_thread.start()

    return render_template("dashboard.html")

@app.route("/user/logout")
def user_logout():
    global active_user, camera_running

    camera_running = False
    with user_lock:
        active_user = None

    session.clear()
    return redirect(url_for("home"))

# =========================
# STATE INFERENCE
# =========================
def infer_state(emotion):
    if emotion in ["Sad", "Angry", "Fear"]:
        return "Discomfort"
    return "Focused"

# =========================
# CAMERA THREAD (FINAL FIX)
# =========================
def run_camera(user):
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    cap = cv2.VideoCapture(0)
    emotion_queue = deque(maxlen=15)

    print("Camera started for user:", user["user_id"])

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.05, 3)

        for (x, y, w, h) in faces:
            face = frame[y:y+h, x:x+w]

            raw = predict_emotion(face)
            emotion_queue.append(raw)
            emotion = Counter(emotion_queue).most_common(1)[0][0]
            state = infer_state(emotion)

            # STORE ONLY FOR THIS USER
            print("sSTORING FOR USER:", user["user_id"])

            store_emotion(
                user["user_id"],
                user["line_id"],
                emotion,
                state
            )

            cv2.rectangle(frame, (x,y), (x+w,y+h), (0,255,0), 2)
            cv2.putText(
                frame,
                f"{emotion} | {state}",
                (x, y-10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0,255,0),
                2
            )

        cv2.imshow("Crowd Emotion Monitoring", frame)

        if cv2.waitKey(1) & 0xFF in [27, ord("q")]:
            break

    cap.release()
    cv2.destroyAllWindows()
    print("📷 Camera closed for user:", user["user_id"])


# =========================
# MAIN
# =========================
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
