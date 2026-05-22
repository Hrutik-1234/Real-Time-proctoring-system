import psutil
import time

start = time.time()

# Target blacklisted background communication/screenshare apps
notAllowed = [
    "discord",
    "whatsapp",
    "telegram",
    "zoom",
    "skype",
    "slack",
    "teams",
    "anydesk",
    "teamviewer"
]

print(f"{'Process Name':<30} {'PID':<8}")
print("-" * 40)

scan_count = 0
flagged_count = 0

# Iterating over active OS processes using psutil (native & fast on macOS)
for process in psutil.process_iter(['pid', 'name']):
    try:
        proc_name = process.info['name']
        proc_id = process.info['pid']
        
        if not proc_name:
            continue
            
        scan_count += 1
        
        for forbidden in notAllowed:
            if forbidden in proc_name.lower():
                print(f"{proc_name:<30} {proc_id:<8}")
                flagged_count += 1
                break
                
    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
        pass

print("-" * 40)
print(f"Scanned {scan_count} active processes.")
print(f"Detected {flagged_count} forbidden proctoring violations.")
end = time.time()
print(f"Execution completed in {end - start:.4f} seconds")