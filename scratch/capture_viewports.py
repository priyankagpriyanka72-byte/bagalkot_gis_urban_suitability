import subprocess
import os
import time

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"

viewports = [
    ("mobile_fixed_390x844", 390, 844),
    ("mobile_fixed_375x667", 375, 667),
    ("mobile_fixed_414x896", 414, 896),
    ("mobile_fixed_320x568", 320, 568),
    ("tablet_fixed_768x1024", 768, 1024),
    ("desktop_fixed_1280x800", 1280, 800)
]

for name, w, h in viewports:
    target_png = os.path.join(artifact_dir, f"{name}.png")
    if os.path.exists(target_png):
        try:
            os.remove(target_png)
        except Exception:
            pass
    cmd = [
        edge_path,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        f"--window-size={w},{h}",
        "--virtual-time-budget=6000",
        f"--screenshot={target_png}",
        "http://127.0.0.1:5000/?pin=756534"
    ]
    subprocess.run(cmd, check=True)
    print(f"Captured {name}: {os.path.exists(target_png)} ({w}x{h})")
    time.sleep(1)
