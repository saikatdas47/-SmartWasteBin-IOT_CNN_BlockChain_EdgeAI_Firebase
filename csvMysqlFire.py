#!/usr/bin/env python3
import csv
import os
import mysql.connector
from mysql.connector import Error
import firebase_admin
from firebase_admin import credentials, firestore

# ---------------- CONFIG ----------------
SERVICE_ACCOUNT_PATH = "/Users/saikatdas/Desktop/IOT Project/New/MIne/smartbin-983b7-firebase-adminsdk-fbsvc-454acdb690.json"
USER_CSV = '/Users/saikatdas/Desktop/IOT Project/New/MIne/userinfo.csv'
WASTE_CSV = '/Users/saikatdas/Desktop/IOT Project/New/MIne/wastelist.csv'

DB_HOST = 'localhost'
DB_USER = 'root'
DB_PASSWORD = ''
DB_NAME = 'recycle_db1'

# ---------------- FIREBASE INIT ----------------
cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
firebase_admin.initialize_app(cred)
db = firestore.client()

# ---------------- FETCH FIRESTORE ----------------
def fetch_firestore_to_csv():
    # Fetch userinfo
    user_ref = db.collection("userinfo")
    user_docs = user_ref.stream()
    with open(USER_CSV, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["VoterID", "Name", "FingerID", "Timestamp"])
        for doc in user_docs:
            data = doc.to_dict()
            writer.writerow([
                data.get("VoterID", ""),
                data.get("Name", ""),
                data.get("FingerID", ""),
                data.get("Timestamp", "")
            ])
    print(f"✅ Userinfo data saved to {USER_CSV}")

    # Fetch wastelist
    waste_ref = db.collection("wastelist")
    waste_docs = waste_ref.stream()
    with open(WASTE_CSV, mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["DateTime", "BinID", "VoterID", "Name", "ClassifiedWaste"])
        for doc in waste_docs:
            data = doc.to_dict()
            writer.writerow([
                data.get("DateTime", ""),
                data.get("BinID", ""),
                data.get("VoterID", ""),
                data.get("Name", ""),
                data.get("ClassifiedWaste", "")
            ])
    print(f"✅ Wastelist data saved to {WASTE_CSV}")

# ---------------- MYSQL IMPORT ----------------
def import_csv_to_mysql(csv_path, table_name, primary_key=None):
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        cursor = conn.cursor()
        print("Connected to MySQL database")

        # Read CSV
        with open(csv_path, newline='') as file:
            reader = csv.DictReader(file)
            rows = list(reader)

        if not rows:
            print(f"No data found in {csv_path}")
            return

        # Create table if not exists
        columns_def = ', '.join([f"{k} VARCHAR(255)" for k in rows[0].keys()])
        pk_stmt = f", PRIMARY KEY({primary_key})" if primary_key else ""
        create_sql = f"CREATE TABLE IF NOT EXISTS {table_name} ({columns_def}{pk_stmt})"
        cursor.execute(create_sql)

        # Insert or ignore duplicates
        placeholders = ', '.join(['%s'] * len(rows[0]))
        columns = ', '.join(rows[0].keys())
        insert_sql = f"INSERT IGNORE INTO {table_name} ({columns}) VALUES ({placeholders})"
        for row in rows:
            cursor.execute(insert_sql, list(row.values()))

        conn.commit()
        print(f"✅ Imported {len(rows)} rows into {table_name}")

    except Error as e:
        print("MySQL Error:", e)
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

# ---------------- MAIN ----------------
if __name__ == "__main__":
    fetch_firestore_to_csv()
    import_csv_to_mysql(USER_CSV, 'userinfo', primary_key='VoterID')
    import_csv_to_mysql(WASTE_CSV, 'wastelist')  # no primary key, just append