import cv2
import numpy as np
import urllib.request
import time

# Download the classic bus image (people standing around)
url = "https://ultralytics.com/images/bus.jpg"
print("Downloading sample image...")
req = urllib.request.urlopen(url)
arr = np.asarray(bytearray(req.read()), dtype=np.uint8)
img = cv2.imdecode(arr, -1)
img = cv2.resize(img, (1280, 720))

# 2 minutes at 5 FPS = 600 frames
fps = 5
frames = 600
out = cv2.VideoWriter("tests/fixtures/recorded/long_loitering_stream.mp4", cv2.VideoWriter_fourcc(*"mp4v"), fps, (1280, 720))

print("Generating 2-minute CCTV stream...")
h, w = img.shape[:2]

for i in range(frames):
    # 1. Add a tiny random camera shake (live feel)
    dx = np.random.randint(-2, 2)
    dy = np.random.randint(-2, 2)
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    shaken = cv2.warpAffine(img, M, (w, h))
    
    # 2. Add slight sensor noise
    noise = np.random.normal(0, 3, shaken.shape).astype(np.uint8)
    noisy = cv2.add(shaken, noise)
    
    # 3. Add a ticking timestamp in the top corner
    current_time = time.strftime("%Y-%m-%d %H:%M:%S")
    cv2.putText(noisy, current_time, (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    out.write(noisy)

out.release()
print("Success! Created tests/fixtures/recorded/long_loitering_stream.mp4")