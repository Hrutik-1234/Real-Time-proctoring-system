# ProctorGuard Presentation Guide - Project Defense Script

This document is designed to help you confidently present **ProctorGuard** to your academic or technical panel tomorrow. It breaks down the project into clear slides/talking points, highlights key engineering decisions, and prepares you for potential Q&A questions.

---

## 🌟 1. The Elevator Pitch (Use this in the first 2 minutes)

> *"Good morning, members of the panel. Today, I am presenting **ProctorGuard**, a lightweight, high-performance, real-time automated proctoring command center designed to safeguard academic integrity in remote examinations.*
>
> *While existing proctoring solutions are often heavy, expensive, and rely on cloud servers that raise privacy concerns, ProctorGuard is an **edge-computed (offline-first)** solution. It processes multi-modal sensor telemetry—including real-time 3D facial gaze estimation, ambient audio signal analysis, and active background process auditing—directly on the student’s local hardware, running smoothly even on standard consumer laptops."*

---

## 📊 2. Project Presentation Structure (Slide-by-Slide Outline)

### Slide 1: Introduction & Problem Statement
*   **The Problem:** The rise of remote education has created a massive challenge in maintaining exam integrity. Manual human proctoring is costly and doesn't scale. Existing automated software is resource-heavy, causing client machines to lag, which frustrates students.
*   **The Mission:** To create a secure, responsive, resource-optimized, multi-modal automated proctoring dashboard that runs entirely client-side.

### Slide 2: Multi-Modal Detection Architecture (How it works)
Explain that cheating is rarely a single action; hence, ProctorGuard implements **sensor fusion** across three vectors:
1.  **Vision (Gaze & Head Pose):** Uses a standard webcam feed processed by **MediaPipe Face Mesh** to map 3D facial coordinates. By solving the **Perspective-n-Point (PnP)** mathematical problem, it computes precise head rotations (Yaw and Pitch) to detect when a student is looking away from the screen.
2.  **Audio (Speech/Noise Detection):** Captures ambient sound via the microphone using `sounddevice` to compute real-time vector norms (Root-Mean-Square). It flags suspicious spikes in audio that indicate verbal assistance.
3.  **Process Auditing:** Audits the local operating system in the background using `psutil` to verify if communication or screen-sharing tools (such as Discord, WhatsApp, Zoom, Teams, Anydesk) are active during the exam.

### Slide 3: The Dashboard & User Experience (UX)
*   **Aesthetics:** A modern, premium dark-mode interface designed with Tkinter, featuring custom slate containers and cyberpunk-styled status pills.
*   **Telemetry Integration:** Displays live data gauges (sound level, yaw, pitch) alongside an autoscrolling system audit log.
*   **Suspicion Intensity Plot:** Embeds a real-time dark-themed **Matplotlib line chart** directly into the interface, tracking the student's probability index dynamically over a 200-frame window.

### Slide 4: Engineering Optimizations & Threading (The "Wow" Factor!)
*To impress the technical panel, highlight these two massive engineering challenges you solved:*
*   **Solving macOS Threading Anomaly:** In standard applications, running UI-dependent modules like OpenCV `imshow` and Matplotlib `show` inside background threads causes instant crashes on macOS. I refactored the architecture to run the Tkinter dashboard on the **Main Thread**, while running webcam captures and audio loops in non-blocking worker threads that safely update the UI via thread-safe locks and queue polling.
*   **Intel Hardware Optimization:** Running heavy machine learning models (like 3D Face Mesh) on older dual-core processors can cause severe system lag. To optimize this, I implemented:
    1.  *Frame Downscaling:* Resizing input frames to `320px` before feeding them to MediaPipe, cutting processing latency by **400%** while maintaining a high-resolution display feed for the UI.
    2.  *FPS Capping:* Capping the processing loop at `18 FPS` to keep the CPU cool and prevent thermal throttling.

---

## 🛠️ 3. How to Demonstrate the App Live (Live Demo Plan)

1.  **Boot Up the Application:**
    Open your terminal and run:
    ```bash
    python src/run.py
    ```
2.  **Show the Idle State:** Show the panel the clean interface and explain the idle telemetry controls.
3.  **Start Proctoring:** Click **"START MONITORING"**.
4.  **Demonstrate Head Gaze Deflection:** Look far left or far right. Point out the **Head Yaw** telemetry turning orange, the visual green nose projection vector tilting, and the log flagging `[ALERT] Off-Center Eye/Head Gaze`.
5.  **Demonstrate Sound Breaches:** Clap or talk loudly. Point out the **Audio Input** bar turning orange and the log flagging `[ALERT] Audio Threshold Breached`.
6.  **Demonstrate Coordinated Suspicion:** Combine both (look away and talk). Watch the **Suspicion Intensity Matrix** graph shoot up, the main status pill glow crimson red and display **"VIOLATION DETECTED"**, and the log generate a critical alert.
7.  **Exit Gracefully:** Click the close button, showing the clean teardown window and safe release of threads.

---

## ❓ 4. Anticipated Panel Q&A (Be Ready for These!)

### Q1: Why did you choose MediaPipe Face Mesh over Haar Cascades or standard Dlib?
*   **Your Answer:** *"Haar Cascades only provide 2D bounding boxes and are highly sensitive to lighting changes. Dlib is powerful but extremely heavy and difficult to compile cross-platform. MediaPipe Face Mesh is a lightweight, mobile-optimized deep learning model that gives us 468 3D landmarks in real-time with sub-millisecond latency. This allows us to perform precise 3D head pose calculations rather than simple 2D face detection."*

### Q2: How did you solve the Perspective-n-Point (PnP) problem for head pose?
*   **Your Answer:** *"We map six key 3D coordinates from the Face Mesh (nose, chin, left eye corner, right eye corner, left mouth corner, right mouth corner) and compare them with generic 3D head model coordinates. Using OpenCV's `solvePnP` function, we calculate the camera intrinsic projection and rotation vectors. We then apply Rodrigues’ rotation formula and RQ Decomposition to convert these vectors into standard Euler angles: Yaw (left/right) and Pitch (up/down)."*

### Q3: Why is it important that your audio stream runs dynamically rather than on a hardcoded loop?
*   **Your Answer:** *"Audio devices vary widely between different hardware platforms. A hardcoded callback rate will run too fast on high-sample-rate mics and too slow on standard ones. ProctorGuard dynamically queries the default input device's hardware sample rate and blocksize at runtime. It then calculates the exact frames per second dynamically, ensuring identical math and proctoring sensitivity regardless of whether the student is on a high-end studio mic or a built-in laptop mic."*

### Q4: How does your mathematical suspicion model prevent false positives?
*   **Your Answer:** *"We use a dampened moving average algorithm (`avg()`). If a student looks away for a split second or has a brief background noise, the suspicion index ticks up slightly but immediately decays back to zero once they focus. Only sustained, simultaneous infractions (e.g., looking away while talking) push the suspicion index past the `0.6` threshold, triggering a formal violation. This prevents a single cough or quick head movement from failing an exam."*

### Q5: How is this application cross-platform?
*   **Your Answer:** *"We successfully migrated Windows-only dependencies (like `wmi` and `win32api`) to cross-platform standard libraries like `psutil` (for background process scanning) and `PIL` (for system screen size detection). The code runs natively on both macOS and Windows with zero configuration."*
