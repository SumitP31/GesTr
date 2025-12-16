# sum_reader_word.py
from arduino_reader import start_readers, read_combined
import threading
import numpy as np
import joblib
import warnings
from collections import deque, Counter

warnings.filterwarnings("ignore")

# ================= CONFIG =================
n = 8
SPACE_CLASS = 0                 # 0–25: A–Z, 26: space
MODEL_PATH = "random_forest_model_8 (3).joblib"

VOTE_WINDOW = 20                 # number of recent predictions
MAJORITY_THRESHOLD = 15           # ≥6 out of 10 required
# ==========================================

model = joblib.load(MODEL_PATH)

_word_buffer = []
total = None
_lock = threading.Lock()

_votes = deque(maxlen=VOTE_WINDOW)
_last_emitted = None


def _process():
    global total, _last_emitted

    for values in read_combined():
        x = np.array(values, dtype=np.float32)
        x_ = x.reshape(1, n * 2)

        pred = int(model.predict(x_)[0])

        _votes.append(pred)

        # Wait until vote window is full
        if len(_votes) < VOTE_WINDOW:
            continue

        # Majority voting
        most_common, count = Counter(_votes).most_common(1)[0]

        # Require strict majority
        if count < MAJORITY_THRESHOLD:
            continue

        # Avoid emitting same symbol repeatedly
        if most_common == _last_emitted:
            continue

        with _lock:
            if most_common == SPACE_CLASS:
                if _word_buffer:
                    total = "".join(_word_buffer)
                    _word_buffer.clear()
            else:
                _word_buffer.append(chr(ord('A') + most_common))

        _last_emitted = most_common


def start():
    start_readers()
    t = threading.Thread(target=_process, daemon=True)
    t.start()
