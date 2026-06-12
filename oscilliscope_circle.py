import sounddevice as sd
import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtWidgets, QtCore
import queue  # <-- NEW: Python's safe waiting room

# --- Configuration ---
CHUNK = 1024
RATE = 44100

BASELOW = 0
BASEHIGH = 130
MIDLOW = 130
MIDHIGH = 440
HIGHLOW = 440
HIGHHIGH = 20000

# NEW: Create the waiting room for our audio data.
# maxsize=10 prevents our computer's memory from filling up if the UI falls behind.
audio_queue = queue.Queue(maxsize=10)

# --- Setup the UI ---
app = QtWidgets.QApplication([])
win = pg.GraphicsLayoutWidget(title="Python Audio Oscilloscope (Stable)")
win.resize(1000, 400)
win.show()

plot = win.addPlot(title="Real-Time Waveform")
plot.hideAxis('bottom')
plot.showGrid(x=True, y=True)

scatter = pg.ScatterPlotItem()
plot.addItem(scatter)

# Define our three circles
scatter.addPoints([
    {'pos': (1, 0), 'brush': 'r', 'size': 20},  # Circle 1: Bass (Red)
    {'pos': (2, 0), 'brush': 'g', 'size': 20},  # Circle 2: Mids (Green)
    {'pos': (3, 0), 'brush': 'b', 'size': 20}   # Circle 3: Highs (Blue)
])
# Center the camera on our three dots
plot.setXRange(0, 4)
plot.setYRange(-1, 1) # Keeps the dots vertically centered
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
call_count = 0

def update_plot():
    global call_count
    call_count += 1
    
    # Check the waiting room
    try:
        # Grab the newest data from the queue



        data = audio_queue.get_nowait()
        fft_data = np.abs(np.fft.rfft(data))
        bass_slice = fft_data[int(BASELOW * CHUNK / RATE):int(BASEHIGH * CHUNK / RATE)]
        mid_slice = fft_data[int(MIDLOW * CHUNK / RATE):int(MIDHIGH * CHUNK / RATE)]
        high_slice = fft_data[int(HIGHLOW * CHUNK / RATE):int(HIGHHIGH * CHUNK / RATE)]

        bass_size = 15
        mid_size = 15
        high_size = 15
        multiplier = 1.5

        
       ## if call_count % 10 == 0:
         ##   print(f"Bass: {np.max(bass_slice):.2f}, Mid: {np.max(mid_slice):.2f}, High: {np.max(high_slice):.2f}")
        
        bass_size += np.mean(bass_slice) * multiplier
        mid_size += np.mean(mid_slice) * multiplier
        high_size += np.mean(high_slice) * multiplier

        scatter.setData([
            {'pos': (1, 0), 'brush': 'r', 'size': bass_size},
            {'pos': (2, 0), 'brush': 'g', 'size': mid_size},
            {'pos': (3, 0), 'brush': 'b', 'size': high_size}
        ])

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