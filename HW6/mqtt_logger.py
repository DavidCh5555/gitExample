import csv
import time
import paramiko
from pathlib import Path
from datetime import datetime
from paho.mqtt import client as mqtt

# ---------- Configuration ----------
# Corregido: espacios eliminados de las cadenas de texto
BROKER_HOST = "127.0.0.1"  # Replace with your Mosquitto server IP
BROKER_PORT = 1883
TOPICS = ["uXX/sensors/temperature", "uXX/sensors/gps",
          "uXX/data/status", "uXX/data/uptime"]
CSV_PATH = Path("mqtt_capture.csv")

# SSH settings to verify Mosquitto status
# Corregido: espacios eliminados y el '2' extra
SSH_HOST = "127.0.0.1"
SSH_USER = "david"
SSH_PASS = "#ChuysMuZ5"
CHECK_CMD = "systemctl is-active mosquitto"  # Corregido: 'is - active' -> 'is-active'


def check_mosquitto_via_ssh():
    print("[ SSH ] Checking Mosquitto service ...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    # Corregido: línea de 'timeout' unida
    ssh.connect(SSH_HOST, username=SSH_USER, password=SSH_PASS, timeout=10)
    _, stdout, _ = ssh.exec_command(CHECK_CMD, timeout=10)
    out = stdout.read().decode().strip()
    ssh.close()
    print(f"[ SSH ] Service state: {out}")


# ---------- MQTT v5 callbacks ----------
def on_connect(client, userdata, flags, reason_code, properties=None):
    print(f"[ MQTT ] Connected ( reason_code = {reason_code} ). Subscribing ...")
    for t in TOPICS:
        client.subscribe(t, qos=1)  # v5 still supports QoS 1


def on_message(client, userdata, msg):
    ts = datetime.utcnow().isoformat()
    payload = msg.payload.decode(errors="replace")
    row = [ts, msg.topic, payload]
    print(f"[ MQTT ] {row}")
    write_row(row)


def write_row(row):
    new_file = not CSV_PATH.exists()
    with CSV_PATH.open("a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["timestamp_utc", "topic", "payload"])
        w.writerow(row)


def main():
    check_mosquitto_via_ssh()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)  # enables v5 callbacks
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=30)
    client.loop_start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[ MQTT ] Stopping ...")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()