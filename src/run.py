import sys
import argparse

def main():
    parser = argparse.ArgumentParser(description="ProctorGuard Real-Time Proctoring Command Center")
    parser.add_argument(
        '--cli', 
        action='store_true', 
        help="Launch legacy CLI mode (separate popups, raw background threads)"
    )
    args = parser.parse_args()

    if args.cli:
        print("[System] Launching in legacy CLI mode...")
        import matplotlib
        matplotlib.use('Agg')
        import audio
        import head_pose
        import detection
        import threading as th
        
        # Original background thread dispatching architecture
        head_pose_thread = th.Thread(target=head_pose.pose)
        audio_thread = th.Thread(target=audio.sound)
        detection_thread = th.Thread(target=detection.run_detection)

        head_pose_thread.start()
        audio_thread.start()
        detection_thread.start()

        head_pose_thread.join()
        audio_thread.join()
        detection_thread.join()
    else:
        print("[System] Booting ProctorGuard Premium Dashboard on Main Thread...")
        # Import inside block to ensure Tkinter initializes cleanly in the correct context
        import dashboard
        dashboard.run_app()

if __name__ == "__main__":
    main()
