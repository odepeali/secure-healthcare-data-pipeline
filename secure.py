from flask import Flask, request, jsonify
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import os
import threading
import time
import requests
import json
from rich.console import Console
from rich.table import Table

app = Flask(__name__)
console = Console()

KEY_FILE = "shared.key"

if os.path.exists(KEY_FILE):
    KEY = open(KEY_FILE, "rb").read()
else:
    KEY = AESGCM.generate_key(bit_length=256)
    open(KEY_FILE, "wb").write(KEY)

aesgcm = AESGCM(KEY)

stored_data = {}

DOCTOR_USERNAME = "aliu olamide"
DOCTOR_PASSWORD = "1234"

def decrypt_data(nonce, ciphertext):
    return aesgcm.decrypt(bytes.fromhex(nonce), bytes.fromhex(ciphertext), None)

@app.route("/receive", methods=["POST"])
def receive_data():
    data = request.json
    stored_data["nonce"] = data["nonce"]
    stored_data["ciphertext"] = data["ciphertext"]

    print("\n[SERVER] Encrypted patient data received.")
    print("[SERVER] Doctor must login to decrypt.\n")

    return jsonify({
        "status": "stored",
        "message": "Data stored securely.",
        "decryption_key": KEY.hex()
    })

def run_server():
    app.run(port=5000)

def encrypt_data(data: bytes):
    nonce = os.urandom(12)
    ciphertext = aesgcm.encrypt(nonce, data, None)
    return nonce.hex(), ciphertext.hex()

def run_client():
    time.sleep(2)

    patient_data = {
        "name": "Bola",
        "BP": "120/80",
        "MP_test": "Positive",
        "PCV_test": "32%",
        "Weight": "70kg",
        "Temperature": "37°C"
    }

    raw = json.dumps(patient_data).encode()
    nonce, ciphertext = encrypt_data(raw)

    payload = {
        "nonce": nonce,
        "ciphertext": ciphertext
    }

    response = requests.post(
        "http://127.0.0.1:5000/receive",
        json=payload
    )

    print("\n[CLIENT] Data sent securely.")
    print("[CLIENT] Server response:", response.json())

def doctor_login():
    print("\n=== DOCTOR LOGIN REQUIRED ===")
    username = input("Username: ").lower()
    password = input("Password: ")

    if username == DOCTOR_USERNAME and password == DOCTOR_PASSWORD:
        print("\n[ACCESS GRANTED]")
        return True
    else:
        print("\n[ACCESS DENIED]")
        return False

def doctor_decrypt():
    if not doctor_login():
        return

    input("\nPress ENTER to decrypt patient data...")

    decrypted = decrypt_data(
        stored_data["nonce"],
        stored_data["ciphertext"]
    )

    data = json.loads(decrypted)

    table = Table(
        title="🔐 Patient Record (Decrypted Securely)",
        show_lines=True,
        header_style="bold magenta"
    )

    table.add_column("Field", style="cyan", justify="left")
    table.add_column("Value", style="green", justify="left")

    table.add_row("Name", data["name"])
    table.add_row("Blood Pressure", data["BP"])
    table.add_row("MP Test", data["MP_test"])
    table.add_row("PCV Test", data["PCV_test"])
    table.add_row("Weight", data["Weight"])
    table.add_row("Temperature", data["Temperature"])

    console.print(table)

if __name__ == "__main__":
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    run_client()

    time.sleep(2)

    doctor_decrypt()

    time.sleep(5)