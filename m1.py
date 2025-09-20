import serial
import time
import csv
import os
from pyfingerprint.pyfingerprint import PyFingerprint

CSV_PATH = "/home/asus/Downloads/IOT_project/m1fig.csv"

def init_fingerprint():
    try:
        f = PyFingerprint('/dev/serial0', 57600, 0xFFFFFFFF, 0x00000000)
        if not f.verifyPassword():
            raise ValueError('Fingerprint sensor password wrong.')
    except Exception as e:
        print('Failed to initialize fingerprint sensor:', e)
        exit(1)
    return f

def enroll_new_fingerprint(f):
    print("Waiting for finger...")
    while not f.readImage():
        pass

    f.convertImage(0x01)

    result = f.searchTemplate()
    position_number = result[0]

    if position_number >= 0:
        print("Fingerprint already exists at position", position_number)
        return position_number

    print("Remove finger...")
    time.sleep(2)

    print("Place the same finger again...")
    while not f.readImage():
        pass

    f.convertImage(0x02)

    if f.compareCharacteristics() == 0:
        raise Exception("Fingerprints do not match")

    f.createTemplate()
    position_number = f.storeTemplate()
    print("New fingerprint enrolled at position", position_number)
    return position_number

def authenticate(f):
    print("Place finger for authentication...")
    while not f.readImage():
        pass
    f.convertImage(0x01)
    result = f.searchTemplate()
    position_number = result[0]
    if position_number == -1:
        print("No match found.")
        return None
    else:
        print("Authorized! Fingerprint ID:", position_number)
        return position_number

def save_to_csv(voterid, name, finger_id):
    file_exists = os.path.isfile(CSV_PATH)
    with open(CSV_PATH, mode="a", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["VoterID", "Name", "FingerID"])
        writer.writerow([voterid, name, finger_id])

def show_user_data(finger_id):
    if not os.path.exists(CSV_PATH):
        print("CSV file not found.")
        return
    with open(CSV_PATH, mode="r") as file:
        reader = csv.DictReader(file)
        for row in reader:
            if str(row["FingerID"]) == str(finger_id):
                print("Matched User Info:", row)
                return
    print("Fingerprint ID not found in CSV.")

if __name__ == "__main__":
    f = init_fingerprint()

    # Step 1: Get user info
    voterid = input("Enter Voter ID: ")
    name = input("Enter Name: ")

    # Step 2: Enroll fingerprint
    finger_id = enroll_new_fingerprint(f)

    # Step 3: Save to CSV
    save_to_csv(voterid, name, finger_id)

    # Step 4: Authenticate
    auth_id = authenticate(f)
    if auth_id is not None:
        show_user_data(auth_id)
