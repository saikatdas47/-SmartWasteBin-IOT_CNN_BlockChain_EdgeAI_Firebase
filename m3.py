#!/usr/bin/env python3
import os
import csv
import time
from io import BytesIO
from datetime import datetime
import numpy as np
from PIL import Image
import requests
import tensorflow as tf
from pyfingerprint.pyfingerprint import PyFingerprint
# CONFIG
MODEL_PATH = '/home/asus/Downloads/IOT_project/best_garbage_model.keras'
CLASS_NAMES = ['biological', 'metal', 'paper', 'plastic']
IP_WEBCAM_URL = 'http://192.168.0.101:8080/shot.jpg'
FINGERPRINT_PORT = '/dev/serial0'
BAUD_RATE = 57600

M1_CSV = '/home/asus/Downloads/IOT_project/m1fig.csv'    # FingerID -> Name, VoterID
OUTPUT_CSV = '/home/asus/Downloads/IOT_project/m3info.csv'

# LOAD MODEL

print("Loading TensorFlow model...")
model = tf.keras.models.load_model(MODEL_PATH, compile=False)
print("Model loaded.")

def prepare_image(img, target_size=(299, 299)):
    img = img.resize(target_size, Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=0)


# FINGERPRINT

def init_fingerprint():
    try:
        f = PyFingerprint(FINGERPRINT_PORT, BAUD_RATE, 0xFFFFFFFF, 0x00000000)
        if not f.verifyPassword():
            raise ValueError("Fingerprint sensor password incorrect")
        print("Fingerprint sensor ready.")
        return f
    except Exception as e:
        print("Failed to initialize fingerprint sensor:", e)
        exit(1)

def authenticate(f):
    print("Place finger...")
    while not f.readImage():
        time.sleep(0.1)
    f.convertImage(0x01)
    result = f.searchTemplate()
    position_number = result[0]
    if position_number == -1:
        return None
    return position_number


# LOOKUP USER

def load_users():
    users = {}
    with open(M1_CSV, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            fid = int(row['FingerID'])
            users[fid] = (row['VoterID'], row['Name'])
    return users

# CLASSIFY WASTE

def classify_waste():
    try:
        resp = requests.get(IP_WEBCAM_URL, timeout=3)
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert('RGB')
        x = prepare_image(img)
        preds = model.predict(x, verbose=0)
        pred_class = CLASS_NAMES[int(np.argmax(preds[0]))]
        return pred_class
    except Exception as e:
        print("Classification failed:", e)
        return "unknown"

# LOG CSV

def log_to_csv(voterid, name, wastetype):
    if wastetype == "unknown":
        print("Classification failed, skipping log.")
        return  # don't write to CSV

    file_exists = os.path.isfile(OUTPUT_CSV)
    with open(OUTPUT_CSV, mode="a", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["DateTime", "VoterID", "Name", "ClassifiedWaste"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), voterid, name, wastetype])

# MAIN

def main():
    users = load_users()
    f = init_fingerprint()
    fid = authenticate(f)

    if fid is None:
        print("Fingerprint not found.")
        return

    if fid not in users:
        print(f"Fingerprint ID {fid} not in m1fig.csv")
        return

    voterid, name = users[fid]
    print(f"Authenticated: {name} (VoterID: {voterid})")

    wastetype = classify_waste()
    print(f"Classified waste: {wastetype}")

    log_to_csv(voterid, name, wastetype)

if __name__ == "__main__":
    main()
