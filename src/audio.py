import sounddevice as sd
import numpy as np
import threading
import time

# Placeholders and global variables (accessed by other modules)
SOUND_AMPLITUDE = 0
AUDIO_CHEAT = 0
IS_RUNNING = False

# Thread-safe synchronization
_lock = threading.Lock()
_stream = None

# Audio analysis variables
SUS_FINDING_FREQUENCY = 2         # Calculates SUS *n* times every second
SOUND_AMPLITUDE_THRESHOLD = 20    # Amplitude threshold for SUS calculation

# Runtime calculation variables
FRAMES_COUNT = 8
AMPLITUDE_LIST = [0] * FRAMES_COUNT
SUS_COUNT = 0
count = 0

def sound_callback(indata, frames, time_info, status):
    """Callback function for the sounddevice InputStream."""
    global SOUND_AMPLITUDE, SUS_COUNT, count, AUDIO_CHEAT
    
    # Calculate root-mean-square or standard vector norm of the input signal
    vnorm = int(np.linalg.norm(indata) * 10)
    
    with _lock:
        AMPLITUDE_LIST.append(vnorm)
        AMPLITUDE_LIST.pop(0)
        count += 1
        
        if count >= FRAMES_COUNT:
            avg_amp = sum(AMPLITUDE_LIST) / FRAMES_COUNT
            SOUND_AMPLITUDE = avg_amp
            
            # Proctoring logic: if volume exceeds threshold, increment suspicion
            if avg_amp > SOUND_AMPLITUDE_THRESHOLD:
                SUS_COUNT += 1
            else:
                SUS_COUNT = 0
                AUDIO_CHEAT = 0
                
            if SUS_COUNT >= 2:
                AUDIO_CHEAT = 1
                SUS_COUNT = 0
                
            count = 0

def start_audio():
    """Start the audio capturing stream cleanly."""
    global IS_RUNNING, _stream, FRAMES_COUNT, AMPLITUDE_LIST, SUS_COUNT, count
    
    with _lock:
        if IS_RUNNING:
            return
        IS_RUNNING = True
        SUS_COUNT = 0
        count = 0

    # Dynamically determine device sample rate and calculate callbacks/sec
    try:
        device_info = sd.query_devices(kind='input')
        samplerate = int(device_info['default_samplerate'])
    except Exception:
        samplerate = 16000  # Safe fallback
        
    blocksize = 1024
    callbacks_per_second = samplerate / blocksize
    
    with _lock:
        FRAMES_COUNT = max(1, int(callbacks_per_second / SUS_FINDING_FREQUENCY))
        AMPLITUDE_LIST = [0] * FRAMES_COUNT

    try:
        _stream = sd.InputStream(
            samplerate=samplerate,
            channels=1,
            blocksize=blocksize,
            callback=sound_callback
        )
        _stream.start()
        print(f"[Audio] Stream started successfully (Sample Rate: {samplerate}Hz, Block Size: {blocksize})")
    except Exception as e:
        print(f"[Audio] Error starting audio stream: {e}")
        with _lock:
            IS_RUNNING = False

def stop_audio():
    """Stop and close the audio capturing stream cleanly."""
    global IS_RUNNING, _stream, AUDIO_CHEAT, SOUND_AMPLITUDE
    
    with _lock:
        if not IS_RUNNING:
            return
        IS_RUNNING = False
        AUDIO_CHEAT = 0
        SOUND_AMPLITUDE = 0

    if _stream:
        try:
            _stream.stop()
            _stream.close()
            print("[Audio] Stream stopped cleanly.")
        except Exception as e:
            print(f"[Audio] Error stopping audio stream: {e}")
        finally:
            _stream = None

def sound():
    """Blocking entry point for backward compatibility / standalone running."""
    start_audio()
    try:
        while IS_RUNNING:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        stop_audio()

if __name__ == "__main__":
    print("Testing audio detection standalone... Press Ctrl+C to stop.")
    sound()