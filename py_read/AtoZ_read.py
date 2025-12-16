import serial
import threading
from datetime import datetime
import queue
import time

# ---------------- CONFIG ----------------
n = 8
BAUD = 9600
PORT1 = "COM11"
PORT2 = "COM3"

recording = False
stop_program = False
current_label_index = 0

# 🔹 NEW: unified label list
LABELS = (
    [chr(ord('A') + i) for i in range(26)] +
    [
        "SPACE",
        "Hi",
        "Bye",
        "Thank you",
        "Sign language",
        "Good morning",
        "We are",
        "Bonjour",
        "Sayonara",
        "Konichiwa"
    ]
)

q1 = queue.Queue()
q2 = queue.Queue()

# 🔹 UPDATED: use LABELS instead of letters
all_data = {label: [] for label in LABELS}


# ---------------- SERIAL READER ----------------
def read_arduino(port, q):
    global stop_program
    ser = serial.Serial(port, BAUD, timeout=1)

    while not stop_program:
        try:
            line = ser.readline().decode(errors="ignore").strip()
        except:
            continue

        if not line:
            continue

        parts = line.split()

        if len(parts) != n:
            continue

        try:
            [float(x) for x in parts]
        except ValueError:
            continue

        q.put(parts)

    ser.close()


# ---------------- COMBINER ----------------
def combiner():
    global recording, stop_program, current_label_index

    while not stop_program:
        if not recording:
            time.sleep(0.05)
            continue

        try:
            v1 = q1.get(timeout=0.2)
            v2 = q2.get(timeout=0.2)
        except queue.Empty:
            continue

        label = LABELS[current_label_index]
        timestamp = datetime.now().isoformat()

        row = [timestamp, label] + v1 + v2
        all_data[label].append(row)

        print(f"[{label}] A1={v1} | A2={v2}")


# ---------------- THREADS ----------------
t1 = threading.Thread(target=read_arduino, args=(PORT1, q1), daemon=True)
t2 = threading.Thread(target=read_arduino, args=(PORT2, q2), daemon=True)
tc = threading.Thread(target=combiner, daemon=True)

t1.start()
t2.start()
tc.start()

print("\nPress ENTER → START recording label")
print("Press ENTER → STOP and move to next label")
print(f"Total labels: {len(LABELS)}\n")


# ---------------- CONTROL LOOP ----------------
try:
    while current_label_index < len(LABELS):
        input()
        recording = not recording

        if recording:
            print(f"\n▶ STARTED recording {LABELS[current_label_index]}")
        else:
            print(f"\n■ STOPPED recording {LABELS[current_label_index]}")

            # flush queues to avoid mixing labels
            with q1.mutex:
                q1.queue.clear()
            with q2.mutex:
                q2.queue.clear()

            current_label_index += 1

            if current_label_index < len(LABELS):
                print(f"Next ENTER will start label {LABELS[current_label_index]}")

except KeyboardInterrupt:
    print("\nStopping…")

stop_program = True
time.sleep(0.5)


# ---------------- SAVE CSV ----------------
tstamp = datetime.now().strftime("%Y%m%d_%H%M%S")
filename = f"en_2x12_{tstamp}.csv"

with open(filename, "w") as f:
    header = (
        "timestamp,label,"
        + ",".join([f"A1_v{i}" for i in range(1, n + 1)]) + ","
        + ",".join([f"A2_v{i}" for i in range(1, n + 1)]) + "\n"
    )
    f.write(header)

    for label in LABELS:
        for row in all_data[label]:
            f.write(",".join(row) + "\n")

print(f"\n📁 Saved CSV with {n} values per Arduino → {filename}")
print("Done.")
