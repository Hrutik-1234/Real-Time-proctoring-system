from PIL import ImageGrab
import numpy as np
import cv2
import datetime
import time

# DETERMINING SCREEN SIZE (Cross-Platform PIL approach)
# This replaces the Windows-only win32api.GetSystemMetrics(0) call.
screen = ImageGrab.grab()
width, height = screen.size
print(f"[Screen Recorder] Primary display resolution detected: {width}x{height}")

time_stamp = datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')
filename = f'screen_capture_{time_stamp}.mp4'

# macOS-friendly H264/MP4 encoder settings
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
captured_video = cv2.VideoWriter(filename, fourcc, 15.0, (width, height)) 

print(f"[Screen Recorder] Recording initialized: {filename} at 15.0 FPS")
print("Press 'q' in the display window to stop recording...")

webcam = cv2.VideoCapture(0)
if not webcam.isOpened():
    print("[Screen Recorder] Warning: Could not open webcam. Recording screen-only.")

try:
    while True:
        # 1. Capture screen using PIL ImageGrab (Cross-Platform)
        img = ImageGrab.grab(bbox=(0, 0, width, height))
        img_np = np.array(img)
        
        # PIL returns RGB, OpenCV needs BGR for rendering and writing
        img_final = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

        # 2. Overlay webcam if available
        if webcam.isOpened():
            ret, frame = webcam.read()
            if ret and frame is not None:
                # Resize webcam frame for pip (Picture-in-Picture) overlay
                frame_h, frame_w, _ = frame.shape
                scale = 0.25  # Overlay at 1/4 webcam size
                pip_w = int(frame_w * scale)
                pip_h = int(frame_h * scale)
                small_frame = cv2.resize(frame, (pip_w, pip_h))
                
                # Copy webcam BGR overlay into top-left of the BGR screen image
                img_final[0:pip_h, 0:pip_w, :] = small_frame

        # 3. Write frame to file & display
        captured_video.write(img_final)
        
        # Downscale visual window representation slightly for user comfort
        preview = cv2.resize(img_final, (int(width * 0.5), int(height * 0.5)))
        cv2.imshow('Proctoring Capture (Preview)', preview)
        
        if cv2.waitKey(66) & 0xFF == ord('q'):  # ~15 FPS display loop rate
            break
finally:
    # Release assets cleanly
    webcam.release()
    captured_video.release()
    cv2.destroyAllWindows()
    print(f"[Screen Recorder] Video saved cleanly as {filename}")
