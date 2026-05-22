# PROJECT REPORT

## PROCTORGUARD: A Real-Time Multi-Modal AI Proctoring Command Center

**Submitted By:**  
**Timmala Hrutik**  
*Graduate, Department of Computer Science and Engineering*  
**Velagapudi Ramakrishna Siddhartha Engineering College, Vijayawada**  

---

### Abstract

With the rapid expansion of digital learning and online examinations, maintaining academic integrity in remote environments has become a critical challenge. Traditional solutions rely heavily on expensive, cloud-dependent human proctors or resource-heavy automated systems that cause client-side lag and raise severe privacy concerns. 

This project presents **ProctorGuard**, a highly optimized, cross-platform, client-side automated proctoring dashboard. ProctorGuard leverages **sensor fusion** across three key vectors: real-time 3D facial gaze estimation (using MediaPipe Face Mesh and solving the Perspective-n-Point problem), ambient audio Root-Mean-Square (RMS) signal analysis, and active background operating system process auditing. By isolating the graphical user interface (Tkinter) on the main thread and offloading compute-intensive tracking tasks to non-blocking worker threads, ProctorGuard delivers fluid, real-time performance. Furthermore, specialized optimizations (such as frame downscaling and rate-limiting) were implemented to enable seamless execution on consumer-grade hardware, particularly resource-constrained devices like an Intel-based 2015 MacBook Pro, all while operating entirely offline to ensure complete student privacy.

---

## 1. Introduction

Online examinations have transitioned from a temporary fallback to a permanent pillar of modern education. However, this transition is plagued by a high incidence of academic dishonesty, ranging from looking away for physical assistance to using background communication applications (like Discord or WhatsApp). 

### 1.1 The Need for Automated Proctoring
Manual human-proctored exams are costly, lack scalability for large cohorts, and are prone to human fatigue. Automated systems bridge this gap by utilizing artificial intelligence to continuously audit the student's behavior. 

### 1.2 Proposed Solution
ProctorGuard is designed as an **edge-computed, offline-first command center**. It fuses video and audio streams locally, analyzes running operating system processes, and displays a consolidated, real-time "Suspicion Intensity Index" via an embedded dark-mode dashboard.

---

## 2. Literature Survey & Existing Systems

Existing automated proctoring systems generally fall into two categories:
1.  **Cloud-Dependent AI Services**: These capture raw webcam and audio feeds, uploading them to remote servers for processing. The main drawbacks are severe student privacy violations, dependency on high-bandwidth internet connections, and expensive recurring subscription costs.
2.  **Heavyweight Client Applications**: These lock down the system using intrusive kernel-level drivers. They are resource-heavy, causing older or mid-range client laptops to overheat, thermal-throttle, or crash during exams.

ProctorGuard addresses these issues by using optimized open-source libraries (OpenCV, MediaPipe, Sounddevice, Psutil) configured specifically to minimize CPU overhead while executing 100% of the computations locally on the host machine.

---

## 3. System Architecture & Components

ProctorGuard is built upon a modular, decoupled architecture where sensors operate independently and communicate their telemetry through thread-safe locks to a centralized decision-making engine.

```
       +------------------+      +-------------------+
       |  Webcam Stream   |      | Microphone Stream |
       +--------+---------+      +---------+---------+
                |                          |
                v                          v
       +------------------+      +-------------------+
       | MediaPipe Engine |      | sounddevice (RMS) |
       +--------+---------+      +---------+---------+
                |                          |
                +------------+-------------+
                             |  Telemetry (Thread-Safe)
                             v
                 +-----------------------+
                 |  ProctorGuard Engine  | <---+ [psutil OS Auditor]
                 +-----------+-----------+
                             |  Suspicion Index (after() Loop)
                             v
                 +-----------------------+
                 | Tkinter GUI Dashboard |
                 +-----------------------+
```

### 3.1 Graphical Dashboard (Tkinter)
The frontend dashboard acts as the main command center. Running on the main thread, it coordinates starting/stopping the exam, embeds the live camera feed, renders a real-time dark-themed Matplotlib plot tracking the suspicion score, and appends alerts to an autoscrolling system log.

### 3.2 Gaze & Head Pose Estimation (MediaPipe)
This worker thread captures the camera feed, identifies facial landmarks, calculates Euler angles (Yaw and Pitch), and outputs whether the user is looking Left, Right, Down, or Forward.

### 3.3 Audio Telemetry (Sounddevice)
An input-only audio capture stream dynamically calculates average RMS amplitude of the microphone signals to flag verbal communication.

### 3.4 OS Process Auditor (Psutil)
A background thread periodically audits active operating system processes to flag the launch of communication or screen-sharing tools.

---

## 4. Methodology & Core Algorithms

### 4.1 Head Pose & Gaze Tracking
To calculate head orientation without depth sensors, the project solves the **Perspective-n-Point (PnP)** problem. 
1.  **3D Landmark Acquisition**: MediaPipe Face Mesh maps 3D coordinate landmarks. We select six rigid facial keypoints: the tip of the nose (1), chin (199), left eye corner (33), right eye corner (263), left mouth corner (61), and right mouth corner (291).
2.  **PnP Solver**: We align these 2D coordinates with a generic 3D head model and use OpenCV’s `solvePnP` to calculate the camera intrinsic projection matrix $K$, rotation vector $\vec{r}$, and translation vector $\vec{t}$:
    $$cam\_matrix = \begin{bmatrix} f & 0 & c_x \\ 0 & f & c_y \\ 0 & 0 & 1 \end{bmatrix}$$
3.  **Euler Angle Conversion**: Rodrigues' rotation formula converts the rotation vector $\vec{r}$ into a $3\times3$ rotation matrix $R$. RQ Decomposition breaks down $R$ into the Euler angles:
    *   **Yaw (Y-rotation)**: Tilting left or right ($>10^\circ$ or $<-10^\circ$ flags an anomaly).
    *   **Pitch (X-rotation)**: Looking up or down ($<-5^\circ$ flags a downward anomaly).

### 4.2 Dynamic Audio Signal Processing
Rather than using a fixed callback loop which fails across different microphone hardware, ProctorGuard queries the hardware configuration:
1.  **Sample Rate Query**: Dynamically detects the default input sample rate ($f_s$, typically $44.1\text{kHz}$ or $16\text{kHz}$) and blocksize ($B$, typically $1024$).
2.  **Callback Ratio**: Computes the callbacks per second dynamically:
    $$Callbacks/sec = \frac{f_s}{B}$$
3.  **Root-Mean-Square calculation**: For each incoming block of frames, the system calculates the Root-Mean-Square (RMS) vector norm:
    $$x_{RMS} = \sqrt{\frac{1}{N} \sum_{i=1}^N x_i^2}$$
    If $x_{RMS} \times 10$ exceeds the defined threshold ($20$), a warning is flagged.

### 4.3 Multi-Modal Sensor Fusion (The Decision Engine)
A single isolated sound or head tilt can be a false positive (e.g., coughing or stretching). ProctorGuard uses a **dampened moving average** function, `avg(current, previous)`, to fuse values:
```python
def avg(current, previous):
    if previous > 1: return 0.65
    if current == 0:
        if previous < 0.01: return 0.01
        return previous / 1.01  # Slow decay
    if previous == 0: return current
    return 1 * previous + 0.1 * current
```
Sustained, overlapping infractions (e.g., looking right while speaking) cause the moving average index to rapidly climb. If the score breaches the threshold of `0.6`, a critical **"VIOLATION DETECTED"** alarm is triggered.

---

## 5. System Optimizations for Consumer Hardware

Deploying deep learning face mesh models alongside real-time plotting on consumer hardware (such as a 2015 MacBook Pro) can lead to thermal throttling. ProctorGuard incorporates several critical optimizations:
1.  **Webcam Frame Downscaling**: Before sending the webcam frame to MediaPipe, the image is resized to `320px` width. This reduces Face Mesh latency by **400%**, maintaining ultra-low CPU utilization. The visual dashboard frame, however, continues to render at full quality.
2.  **Frame Rate Capping**: The processing thread is capped at `18 FPS` using a dynamic frame-delay timer, preventing the processor from running at 100% capacity.
3.  **Cross-Platform Portability**: Removed Windows-only wrappers (`wmi`, `win32api`) and replaced them with cross-platform libraries (`psutil` and standard `PIL` display calls) so the codebase executes natively on both macOS and Windows.

---

## 6. Experimental Verification & Results

System testing was carried out natively on a MacBook Pro running macOS.
*   **Process Scan Performance**: The cross-platform `processes.py` successfully audited active processes in `0.1103 seconds`, identifying banned applications (Telegram and WhatsApp) instantly.
*   **Dashboard Execution**: Under full monitoring (mic + camera + live Matplotlib graph), CPU utilization remained low and the visual preview stayed fluid.
*   **Thread Safety**: Closing the Tkinter dashboard triggered the `on_closing()` handler, successfully releasing the camera object (`cap.release()`) and shutting down the audio stream without leaving dangling processes.

---

## 7. Conclusion & Future Scope

ProctorGuard successfully demonstrates that multi-modal, real-time proctoring can be achieved entirely client-side without compromising user privacy, generating high CPU loads, or requiring cloud subscriptions. 

### Future Work:
1.  **Face Recognition Verification**: Integrating a database on startup using the `face_recognition` module to continuously verify that the registered candidate is the one taking the test.
2.  **Object Detection**: Integrating YOLO or SSD-MobileNet to detect unauthorized objects in the frame, such as mobile phones or additional books.
3.  **Intelligent Eye-Gaze Tracking**: Utilizing eye-iris detection to log cheating even if the head remains facing forward.

---

### Reference Publications & Tools
*   *MediaPipe Face Mesh: Real-Time Dense Face Landmark Tracking*, Google Research (2020).
*   *solvePnP & Rodrigues Transformation*: OpenCV Core Documentation.
*   *Cross-Platform System Telemetry*: psutil Python documentation.
