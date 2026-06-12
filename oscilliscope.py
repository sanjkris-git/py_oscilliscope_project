import sounddevice as sd
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtWidgets, QtCore
import queue  # <-- NEW: Python's safe waiting room

# --- Configuration ---
CHUNK = 1024
RATE = 44100

# NEW: Create the waiting room for our audio data.
# maxsize=10 prevents our computer's memory from filling up if the UI falls behind.
audio_queue = queue.Queue(maxsize=10)

# --- Setup the UI ---
app = QtWidgets.QApplication([])
win = pg.GraphicsLayoutWidget(title="Python Audio Oscilloscope (Stable)")
win.resize(1000, 400)
win.show()

plot = win.addPlot(title="Real-Time Waveform")
plot.setYRange(-1, 1)
plot.hideAxis('bottom')
plot.showGrid(x=True, y=True)
curve = plot.plot(pen=pg.mkPen('c', width=2))

# --- The Audio Worker (Background Thread) ---
def audio_callback(indata, frames, time, status):
    if status:
        print(f"Status: {status}")
    
    # Grab the data
    audio_data = indata[:, 0].copy()
    
    # Put it in the waiting room.
    # If the room is full, we just drop this specific chunk so we don't crash.
    try:
        audio_queue.put_nowait(audio_data)
    except queue.Full:
        pass

# --- The UI Worker (Main Thread) ---
def update_plot():
    # Check the waiting room
    try:
        # Grab the newest data from the queue
        data = audio_queue.get_nowait()
        curve.setData(data)
    except queue.Empty:
        # If the waiting room is empty, do nothing
        pass

# NEW: Set up a timer to make the UI Worker check the waiting room continuously
timer = QtCore.QTimer()
timer.timeout.connect(update_plot)
timer.start(20)  # Check every 20 milliseconds

# --- Start the Stream ---
print("Starting stable oscilloscope...")

try:
    with sd.InputStream(channels=1, samplerate=RATE, blocksize=CHUNK, callback=audio_callback):
        QtWidgets.QApplication.instance().exec_()
except Exception as e:
    print(f"Could not start audio stream: {e}")