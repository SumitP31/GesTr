# sum_module.py
from arduino_reader import start_readers, read_combined
import threading
import numpy as np
import joblib
import warnings
from collections import deque, Counter

warnings.filterwarnings("ignore")

# ================= CONFIG =================
n = 8                           # values per Arduino
MODEL_PATH = "random_forest_model_8 (3).joblib"

VOTE_WINDOW = 10                # number of recent predictions
MAJORITY_THRESHOLD = 6          # ≥6 out of 10 required
# ==========================================

model = joblib.load(MODEL_PATH)

total = None                    # exported character

_votes = deque(maxlen=VOTE_WINDOW)
_last_emitted = None


def _process():
    global total, _last_emitted

    for values in read_combined():
        x = np.array(values, dtype=np.float32)
        x_ = x.reshape(1, n * 2)

        pred = int(model.predict(x_)[0])
        _votes.append(pred)

        # Wait until window fills
        if len(_votes) < VOTE_WINDOW:
            continue

        # Majority vote
        most_common, count = Counter(_votes).most_common(1)[0]

        if count < MAJORITY_THRESHOLD:
            continue

        # Avoid repeated emission
        if most_common == _last_emitted:
            continue

        # Convert to character
        if 0 <= most_common < 26:
            total = chr(ord('A') + most_common)
            _last_emitted = most_common


def start():
    start_readers()
    t = threading.Thread(target=_process, daemon=True)
    t.start()
