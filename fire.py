import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime

# Step 1: Initialize Firestore with your service account JSON
cred = credentials.Certificate("smartbin-983b7-firebase-adminsdk-fbsvc-454acdb690.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

# Step 2: Add a demo user
def add_demo_user():
    user_ref = db.collection("test_users").document("USER001")
    user_ref.set({
        "UserID": "USER001",
        "Name": "Alice",
        "Role": "Tester"
    })
    print("✅ Demo user added")

# Step 3: Add a demo log (with random ID)
def add_demo_log():
    log_ref = db.collection("test_logs").document()
    log_ref.set({
        "LogTime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "UserID": "USER001",
        "Action": "Checked Firestore Connection"
    })
    print("✅ Demo log added")

# Step 4: Read back user
def read_demo_user():
    user_ref = db.collection("test_users").document("USER001").get()
    if user_ref.exists:
        print("👤 User Data:", user_ref.to_dict())
    else:
        print("⚠️ No such user found!")

# Step 5: Read all logs
def read_demo_logs():
    logs = db.collection("test_logs").stream()
    print("📜 Logs:")
    for log in logs:
        print(log.id, "=>", log.to_dict())

# Run demo
if __name__ == "__main__":
    add_demo_user()
    add_demo_log()
    read_demo_user()
    read_demo_logs()