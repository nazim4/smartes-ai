import cv2
import numpy as np
import urllib.request

# Download a sample image with a person (the classic YOLO bus image)
url = "https://ultralytics.com/images/bus.jpg"
print("Downloading sample image...")
req = urllib.request.urlopen(url)
arr = np.asarray(bytearray(req.read()), dtype=np.uint8)
img = cv2.imdecode(arr, -1)

# Resize to 1080p
img = cv2.resize(img, (1920, 1080))

# Create a 20-second video at 5fps (100 frames)
fps = 5
out = cv2.VideoWriter("sample_video.mp4", cv2.VideoWriter_fourcc(*"mp4v"), fps, (1920, 1080))

print("Generating video...")
for _ in range(100):
    out.write(img)
out.release()
print("Success! Created sample_video.mp4")