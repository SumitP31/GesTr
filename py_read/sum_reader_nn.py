# sum_module.py
from arduino_reader import start_readers, read_combined
import threading
import numpy as np
import tensorflow as tf
from collections import deque, Counter
import warnings

warnings.filterwarnings("ignore")

# ================= CONFIG =================
n = 8                            # values per Arduino
MODEL_PATH = "my_model_8.keras"

VOTE_WINDOW = 10                 # number of recent predictions
MAJORITY_THRESHOLD = 6           # ≥6 out of 10 required
# ==========================================

total = None                     # exported character
model = tf.keras.models.load_model(MODEL_PATH)

_votes = deque(maxlen=VOTE_WINDOW)
_last_emitted = None


def _process():
    global total, _last_emitted

    for values in read_combined():
        x = np.array(values, dtype=np.float32)
        x_ = x.reshape(1, 2 * n)

        # Predict class index
        pred = int(np.argmax(model.predict(x_, verbose=0), axis=1)[0])
        _votes.append(pred)

        # Wait until vote window fills
        if len(_votes) < VOTE_WINDOW:
            continue

        # Majority vote
        most_common, count = Counter(_votes).most_common(1)[0]

        if count < MAJORITY_THRESHOLD:
            continue

        # Avoid repeated emission
        if most_common == _last_emitted:
            continue

        # Convert to character (A–Z)
        if 0 <= most_common < 26:
            total = chr(ord('A') + most_common)
            _last_emitted = most_common


def start():
    start_readers()
    t = threading.Thread(target=_process, daemon=True)
    t.start()
