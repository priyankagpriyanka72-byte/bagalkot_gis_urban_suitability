import subprocess
import os

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"

def capture(name, width, height, url="http://127.0.0.1:5000/?pin=756534"):
    target_png = os.path.join(artifact_dir, f"{name}.png")
    cmd = [
        edge_path,
        "--headless",
        "--no-sandbox",
        "--disable-gpu",
        f"--window-size={width},{height}",
        "--virtual-time-budget=7000",
        f"--screenshot={target_png}",
        url
    ]
    subprocess.run(cmd, check=True)
    print(f"Captured {name}: {os.path.exists(target_png)} ({width}x{height})")
    return target_png

if __name__ == "__main__":
    capture("mobile_initial_390x844", 390, 844)
    capture("mobile_initial_375x667", 375, 667)
    capture("mobile_initial_414x896", 414, 896)
    capture("mobile_initial_768x1024", 768, 1024)
