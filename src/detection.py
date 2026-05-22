# detection.py
import time
import audio
import head_pose
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

PLOT_LENGTH = 200

# Placeholders (accessed by dashboard and other scripts)
GLOBAL_CHEAT = 0
PERCENTAGE_CHEAT = 0
CHEAT_THRESH = 0.6
XDATA = list(range(PLOT_LENGTH))
YDATA = [0] * PLOT_LENGTH

def avg(current, previous):
    """Calculates a moving average/dampened cheat index."""
    if previous > 1:
        return 0.65
    if current == 0:
        if previous < 0.01:
            return 0.01
        return previous / 1.01
    if previous == 0:
        return current
    return 1 * previous + 0.1 * current

def process():
    """Calculates and updates PERCENTAGE_CHEAT and GLOBAL_CHEAT based on sub-sensor alerts."""
    global GLOBAL_CHEAT, PERCENTAGE_CHEAT
    
    # Core mathematical mapping of cheat indicators
    if GLOBAL_CHEAT == 0:
        if head_pose.X_AXIS_CHEAT == 0:
            if head_pose.Y_AXIS_CHEAT == 0:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.2, PERCENTAGE_CHEAT)
            else:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0.2, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.4, PERCENTAGE_CHEAT)
        else:
            if head_pose.Y_AXIS_CHEAT == 0:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0.1, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.4, PERCENTAGE_CHEAT)
            else:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0.15, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.25, PERCENTAGE_CHEAT)
    else:
        if head_pose.X_AXIS_CHEAT == 0:
            if head_pose.Y_AXIS_CHEAT == 0:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.55, PERCENTAGE_CHEAT)
            else:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0.55, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.85, PERCENTAGE_CHEAT)
        else:
            if head_pose.Y_AXIS_CHEAT == 0:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0.6, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.85, PERCENTAGE_CHEAT)
            else:
                if audio.AUDIO_CHEAT == 0:
                    PERCENTAGE_CHEAT = avg(0.5, PERCENTAGE_CHEAT)
                else:
                    PERCENTAGE_CHEAT = avg(0.85, PERCENTAGE_CHEAT)

    if PERCENTAGE_CHEAT > CHEAT_THRESH:
        GLOBAL_CHEAT = 1
    else:
        GLOBAL_CHEAT = 0

    return PERCENTAGE_CHEAT, GLOBAL_CHEAT

def run_detection():
    """Standalone Matplotlib loop (for backward compatibility)."""
    global XDATA, YDATA
    
    # Configure interactive plotting backend just in case
    try:
        import matplotlib
        matplotlib.use('TkAgg')
    except Exception:
        pass
        
    fig, ax = plt.subplots()
    ax.set_xlim(0, PLOT_LENGTH)
    ax.set_ylim(0, 1)
    ax.set_title("Suspicious Behaviour Detection (Standalone)")
    ax.set_xlabel("Time")
    ax.set_ylabel("Cheat Probability")
    line, = ax.plot(XDATA, YDATA, 'r-')

    # Start audio and video streams standalone
    audio.start_audio()
    head_pose.start_pose()

    def update_plot(frame):
        global YDATA
        percentage, cheat_status = process()
        YDATA.pop(0)
        YDATA.append(percentage)
        ax.lines[0].set_ydata(YDATA)
        print(f"Cheat percent: {percentage:.4f} | Status: {'CHEATING' if cheat_status else 'SECURE'}")
        return line,

    ani = FuncAnimation(fig, update_plot, interval=200, save_count=PLOT_LENGTH)
    
    try:
        plt.show()
    finally:
        audio.stop_audio()
        head_pose.stop_pose()

if __name__ == "__main__":
    run_detection()
