import torch
from transformers import AutoModelForSequenceClassification
from arduino_reader import start_readers, read_combined
import threading
import time
import tensorflow as tf
from tensorflow import keras
import numpy as np
import warnings
warnings.filterwarnings("ignore")

# 1. Load the model from the Hub
# 'trust_remote_code=True' is required for custom architectures like Gestr-JEPA
model_id = "sattwik21/gestr-jepa-isl"
print(f"Loading model from {model_id}...")

model = AutoModelForSequenceClassification.from_pretrained(
    model_id, 
    trust_remote_code=True
)
model.eval()

n = 8  # number of values per Arduino
total = None  # exported

def _process():
    global total
    with torch.no_grad():
        
        for values in read_combined():
            # print(values[0])
            x = np.array(values, dtype=np.float32)
            x_ = x.reshape(1, 2 * n)   # add batch dimension

            x_tensor = torch.from_numpy(x_)   # NumPy → Torch Tensor


            # The model forward pass returns a dict containing loss, logits, and hidden_states
            outputs = model(sensor_values=x_tensor)
            logits = outputs["logits"]            # The Linear Probe output
            
            # Get Prediction
            predicted_idx = torch.argmax(logits, dim=1).item()
            predicted_letter = model.config.id2label[predicted_idx]

            # y = np.argmax(model.predict(x_, verbose=0), axis=1)
            # print("Predicted letter index:", y[0])
            # print(np.argmax(model.predict(x_), axis=1))
            total = predicted_letter  # to string
            # print("Predicted letter:", total)

def start():
    # time.sleep(1)  # wait for serial connections
    start_readers()
    t = threading.Thread(target=_process)
    t.daemon = True
    t.start()
