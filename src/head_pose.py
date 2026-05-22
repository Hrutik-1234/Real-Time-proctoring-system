import cv2
import mediapipe as mp
import numpy as np
import threading
import time

# Module-level globals (accessed by other modules)
x = 0                                       # X axis head pose (pitch)
y = 0                                       # Y axis head pose (yaw)
X_AXIS_CHEAT = 0
Y_AXIS_CHEAT = 0
IS_RUNNING = False
LATEST_FRAME = None                         # RGB frame processed and annotated

# Thread synchronization
_lock = threading.Lock()

def start_pose(resize_width=320, fps_limit=20):
    """Starts the head pose tracking loop in a thread-safe manner."""
    global IS_RUNNING, LATEST_FRAME, x, y, X_AXIS_CHEAT, Y_AXIS_CHEAT
    
    with _lock:
        if IS_RUNNING:
            return
        IS_RUNNING = True
        x = 0
        y = 0
        X_AXIS_CHEAT = 0
        Y_AXIS_CHEAT = 0
        LATEST_FRAME = None
        
    threading.Thread(target=_pose_loop, args=(resize_width, fps_limit), daemon=True).start()

def stop_pose():
    """Stops the head pose tracking cleanly."""
    global IS_RUNNING, LATEST_FRAME, X_AXIS_CHEAT, Y_AXIS_CHEAT
    with _lock:
        IS_RUNNING = False
        X_AXIS_CHEAT = 0
        Y_AXIS_CHEAT = 0
        LATEST_FRAME = None
    # Let cv2 capture release in its loop

def _pose_loop(resize_width=320, fps_limit=20):
    """Internal camera and MediaPipe loop running in a worker thread."""
    global x, y, X_AXIS_CHEAT, Y_AXIS_CHEAT, LATEST_FRAME, IS_RUNNING
    
    mp_face_mesh = mp.solutions.face_mesh
    face_mesh = mp_face_mesh.FaceMesh(min_detection_confidence=0.5, min_tracking_confidence=0.5)
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[Head Pose] Error: Could not open camera.")
        with _lock:
            IS_RUNNING = False
        return
        
    mp_drawing = mp.solutions.drawing_utils
    frame_delay = 1.0 / fps_limit
    
    while True:
        with _lock:
            if not IS_RUNNING:
                break
                
        start_time = time.time()
        success, frame = cap.read()
        if not success:
            time.sleep(0.01)
            continue
            
        # Flip horizontally for natural selfie view and convert from BGR to RGB
        image = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
        img_h, img_w, img_c = image.shape
        
        # PERFORMANCE OPTIMIZATION (MacBook Pro 2015 Core i5/i7):
        # Resize frame for MediaPipe detection. This cuts face mesh latency by ~4x,
        # while keeping the display image high-resolution.
        scale = resize_width / img_w
        small_h = int(img_h * scale)
        small_image = cv2.resize(image, (resize_width, small_h))
        
        # To improve performance
        small_image.flags.writeable = False
        results = face_mesh.process(small_image)
        small_image.flags.writeable = True
        
        face_ids = [33, 263, 1, 61, 291, 199]
        face_3d = []
        face_2d = []
        
        if results.multi_face_landmarks:
            for face_landmarks in results.multi_face_landmarks:
                # Draw the dense contours on the high-res image
                mp_drawing.draw_landmarks(
                    image=image,
                    landmark_list=face_landmarks,
                    connections=mp_face_mesh.FACEMESH_CONTOURS,
                    landmark_drawing_spec=None
                )
                
                # Scale landmarks back to original high-res size for PnP calculation
                for idx, lm in enumerate(face_landmarks.landmark):
                    if idx in face_ids:
                        if idx == 1:
                            nose_2d = (lm.x * img_w, lm.y * img_h)
                            nose_3d = (lm.x * img_w, lm.y * img_h, lm.z * 8000)
                            
                        lx, ly = int(lm.x * img_w), int(lm.y * img_h)
                        face_2d.append([lx, ly])
                        face_3d.append([lx, ly, lm.z])
                        
                if len(face_2d) == 6:
                    face_2d = np.array(face_2d, dtype=np.float64)
                    face_3d = np.array(face_3d, dtype=np.float64)
                    
                    # Camera Intrinsic Matrix
                    focal_length = 1 * img_w
                    cam_matrix = np.array([[focal_length, 0, img_h / 2],
                                           [0, focal_length, img_w / 2],
                                           [0, 0, 1]])
                    dist_matrix = np.zeros((4, 1), dtype=np.float64)
                    
                    # Solve Perspective-n-Point
                    success_pnp, rot_vec, trans_vec = cv2.solvePnP(face_3d, face_2d, cam_matrix, dist_matrix)
                    if success_pnp:
                        rmat, _ = cv2.Rodrigues(rot_vec)
                        angles, _, _, _, _, _ = cv2.RQDecomp3x3(rmat)
                        
                        pitch = angles[0] * 360
                        yaw = angles[1] * 360
                        
                        with _lock:
                            x = pitch
                            y = yaw
                            
                            # Proctoring Rules:
                            # Yaw is left/right tilting (Y is set as X_AXIS_CHEAT in original code logic)
                            if yaw < -10 or yaw > 10:
                                X_AXIS_CHEAT = 1
                            else:
                                X_AXIS_CHEAT = 0
                                
                            # Pitch is up/down tilting (X is set as Y_AXIS_CHEAT in original code logic)
                            if pitch < -5:
                                Y_AXIS_CHEAT = 1
                            else:
                                Y_AXIS_CHEAT = 0
                                
                        # Determine HUD Text
                        if yaw < -10:
                            text = "Looking Left"
                        elif yaw > 10:
                            text = "Looking Right"
                        elif pitch < -5:
                            text = "Looking Down"
                        else:
                            text = "Forward"
                            
                        annot_text = f"{text} (Yaw: {int(yaw)} | Pitch: {int(pitch)})"
                        
                        # Project Nose Line
                        nose_3d_projection, _ = cv2.projectPoints(nose_3d, rot_vec, trans_vec, cam_matrix, dist_matrix)
                        p1 = (int(nose_2d[0]), int(nose_2d[1]))
                        p2 = (int(nose_3d_projection[0][0][0]), int(nose_3d_projection[0][0][1]))
                        cv2.line(image, p1, p2, (0, 255, 0), 2)  # Green nose projection line
                        
                        # Render HUD overlay
                        cv2.putText(image, annot_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 0), 2)
        else:
            with _lock:
                X_AXIS_CHEAT = 0
                Y_AXIS_CHEAT = 0
                
        # Expose latest RGB frame safely
        with _lock:
            LATEST_FRAME = image
            
        # Dynamic delay capping to keep CPU usage low
        elapsed = time.time() - start_time
        sleep_time = max(0.005, frame_delay - elapsed)
        time.sleep(sleep_time)
        
    cap.release()
    face_mesh.close()
    print("[Head Pose] Capture stream released cleanly.")

def pose():
    """Standalone blocking entry point (for backward compatibility)."""
    start_pose(resize_width=320, fps_limit=30)
    print("[Head Pose] Standalone started. Press ESC on the OpenCV window to exit...")
    try:
        while True:
            frame = None
            with _lock:
                if not IS_RUNNING:
                    break
                if LATEST_FRAME is not None:
                    # Convert RGB back to BGR for cv2 display
                    frame = cv2.cvtColor(LATEST_FRAME, cv2.COLOR_RGB2BGR)
            
            if frame is not None:
                cv2.imshow('Head Pose Estimation', frame)
                
            if cv2.waitKey(30) & 0xFF == 27:
                break
    finally:
        stop_pose()
        time.sleep(0.5)  # Let worker thread release cap
        cv2.destroyAllWindows()

if __name__ == "__main__":
    pose()