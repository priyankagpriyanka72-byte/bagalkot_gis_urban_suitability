import subprocess
import os
from PIL import Image

edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
artifact_dir = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e"
target_png = os.path.join(artifact_dir, "portal_fixed_sidebar_open.png")

cmd = [
    edge_path,
    "--headless=new",
    "--disable-gpu",
    "--window-size=1600,1000",
    "--virtual-time-budget=6000",
    f"--screenshot={target_png}",
    "http://127.0.0.1:5000/"
]
subprocess.run(cmd, check=True)
print("Screenshot captured:", os.path.exists(target_png))
