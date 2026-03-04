from pymongo import MongoClient
from urllib.parse import quote_plus
from datetime import datetime

# =========================
# MONGODB CONNECTION
# =========================
username = quote_plus("admin")
password = quote_plus("admin@12345")

MONGO_URI = (
    f"mongodb+srv://{username}:{password}"
    "@cluster0.drkuvlt.mongodb.net/"
    "?retryWrites=true&w=majority&appName=Cluster0"
)

client = MongoClient(MONGO_URI)
db = client["crowd_analysis"]

# =========================
# COLLECTIONS
# =========================
users_col = db["users"]
emotion_col = db["person_emotions"]
admins_col = db["admins"]

# =========================
# ADMIN FUNCTIONS
# =========================

def create_default_admin():
    """
    Create a default admin if no admins exist.
    Runs safely every time.
    """
    if admins_col.count_documents({}) == 0:
        admins_col.insert_one({
            "username": "admin",
            "password": "admin123"  # demo only
        })
        print("✅ Default admin created (admin / admin123)")

def validate_admin(username, password):
    """
    Validate admin login credentials.
    """
    return admins_col.find_one({
        "username": username,
        "password": password
    })

def add_admin(username, password):
    """
    Add a new admin account.
    """
    admins_col.insert_one({
        "username": username,
        "password": password,
        "created_at": datetime.now()
    })
    print("✅ New admin added:", username)

# =========================
# USER ENROLLMENT FUNCTIONS
# =========================

def store_user(user_id, line_id):
    """
    Store enrolled user.
    """
    users_col.insert_one({
        "user_id": user_id,
        "line_id": line_id,
        "enrolled_at": datetime.now()
    })
    print("✅ User enrolled:", user_id)

def get_all_users():
    """
    Get all enrolled users (for admin dashboard).
    """
    return list(users_col.find().sort("enrolled_at", -1))

def get_latest_user():
    """
    Get most recently enrolled user (for camera).
    """
    return users_col.find_one(sort=[("enrolled_at", -1)])

# =========================
# EMOTION STORAGE
# =========================

def store_emotion(user_id, line_id, emotion, state):
    """
    Store detected emotion and state.
    """
    emotion_col.insert_one({
        "user_id": user_id,
        "line_id": line_id,
        "emotion": emotion,
        "state": state,
        "timestamp": datetime.now()
    })
    print("✅ Emotion stored for:", user_id)
