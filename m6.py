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
import RPi.GPIO as GPIO

# =========================
# CONFIG
# =========================
MODEL_PATH = '/home/asus/Downloads/IOT_project/best_garbage_model.keras'
CLASS_NAMES = ['biological', 'metal', 'paper', 'plastic']
IP_WEBCAM_URL = 'http://192.168.0.101:8080/shot.jpg'
FINGERPRINT_PORT = '/dev/serial0'
BAUD_RATE = 57600

M1_CSV = '/home/asus/Downloads/IOT_project/m1fig.csv'
OUTPUT_CSV = '/home/asus/Downloads/IOT_project/m3info.csv'

WAIT_SEC = 2  # seconds to wait while motor at target position

# Motor pins (ULN2003)
IN1, IN2, IN3, IN4 = 4, 17, 27, 22
control_pins = [IN1, IN2, IN3, IN4]
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
for pin in control_pins:
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, 0)

# ----- Servo setup (added, keeps the rest unchanged) -----
servo_pin = 13  # GPIO13 (BCM numbering)
GPIO.setup(servo_pin, GPIO.OUT)
pwm = GPIO.PWM(servo_pin, 50)  # 50Hz
pwm.start(0)

def set_angle(angle):
    duty = 2.5 + (angle / 18)
    pwm.ChangeDutyCycle(duty)
    time.sleep(0.5)  # allow servo to move
    pwm.ChangeDutyCycle(0)
# ---------------------------------------------------------

# Half-step sequence
halfstep_seq = [
    [1,0,0,0],
    [1,1,0,0],
    [0,1,0,0],
    [0,1,1,0],
    [0,0,1,0],
    [0,0,1,1],
    [0,0,0,1],
    [1,0,0,1]
]

STEPS_PER_REV = 4096
angle_to_steps = {
    90:  STEPS_PER_REV // 4,
    180: (STEPS_PER_REV // 4) * 2,
    270: (STEPS_PER_REV // 4) * 3,
    360: STEPS_PER_REV
}

def rotate_steps(steps, direction=1, delay=0.002):
    step_counter = 0
    for _ in range(steps):
        for pin in range(4):
            GPIO.output(control_pins[pin], halfstep_seq[step_counter][pin])
        step_counter = (step_counter + direction) % 8
        time.sleep(delay)

def rotate_degree(angle, direction=1):
    steps = angle_to_steps.get(angle)
    if steps:
        rotate_steps(steps, direction)
    else:
        print("Angle not supported!")

def motor_cycle(angle):
    if angle == 0:
        return
    print(f"Rotating to {angle} degrees...")
    # support negative angles without changing your mapping
    forward_dir = 1 if angle >= 0 else -1
    rotate_degree(abs(angle), direction=forward_dir)

    # keep your existing WAIT_SEC pause
    time.sleep(WAIT_SEC)
    # ensure total wait is 10s before servo, without changing WAIT_SEC above
    if WAIT_SEC < 10:
        time.sleep(10 - WAIT_SEC)

    # servo action: open -> wait -> close
    print("Opening servo...")
    set_angle(180)
    time.sleep(2)  # hold open (same as your standalone snippet)
    print("Closing servo...")
    set_angle(0)
    time.sleep(2)

    print("Returning to 0 degrees...")
    rotate_degree(abs(angle), direction=-forward_dir)

# =========================
# LOAD MODEL
# =========================
print("Loading TensorFlow model...")
model = tf.keras.models.load_model(MODEL_PATH, compile=False)
print("Model loaded.")

def prepare_image(img, target_size=(299, 299)):
    img = img.resize(target_size, Image.Resampling.LANCZOS)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=0)

# =========================
# FINGERPRINT
# =========================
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

# =========================
# LOAD USERS
# =========================
def load_users():
    users = {}
    with open(M1_CSV, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            fid = int(row['FingerID'])
            users[fid] = (row['VoterID'], row['Name'])
    return users

# =========================
# CLASSIFY WASTE
# =========================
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

# =========================
# LOG CSV
# =========================
def log_to_csv(voterid, name, wastetype):
    if wastetype == "unknown":
        print("Classification failed, skipping log.")
        return
    file_exists = os.path.isfile(OUTPUT_CSV)
    with open(OUTPUT_CSV, mode="a", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["DateTime", "VoterID", "Name", "ClassifiedWaste"])
        writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), voterid, name, wastetype])

# =========================
# MAIN
# =========================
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

    # MOTOR ACTION BASED ON CLASS
    motor_angles = {
        "paper": 0,
        "metal": 90,
        "biological": 180,
        "plastic": -90
    }
    angle = motor_angles.get(wastetype, 0)
    motor_cycle(angle)

if __name__ == "__main__":
    try:
        main()
    finally:
        # stop servo PWM first, then clean up GPIO
        pwm.stop()
        GPIO.cleanup()