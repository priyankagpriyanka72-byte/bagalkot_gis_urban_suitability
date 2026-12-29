"""
Bagalkot GIS Urban Suitability & Land Availability Portal
Remote Mobile Access & Cloudflare Tunnel Runner

Starts or connects to the Flask application on port 5000, launches cloudflared,
extracts the public https://*.trycloudflare.com URL, and displays easy-to-use
access links and QR code for opening the portal from mobile phones anywhere.
"""

import os
import sys
import re
import time
import socket
import urllib.request
import subprocess
import signal

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
CLOUDFLARED_EXE = os.path.join(BASE_DIR, "cloudflared.exe")
VENV_PYTHON = os.path.join(BASE_DIR, ".venv", "Scripts", "python.exe")
PYTHON_EXE = VENV_PYTHON if os.path.exists(VENV_PYTHON) else sys.executable
URL_FILE_TXT = os.path.join(BASE_DIR, "mobile_access_url.txt")
URL_FILE_HTML = os.path.join(BASE_DIR, "mobile_access_url.html")
ACCESS_PIN = "756534"

def is_port_in_use(port=5000):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0

def is_bagalkot_gis_running(port):
    """Returns True only if the service on `port` is this Bagalkot GIS backend."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as resp:
            if resp.status == 200:
                body = resp.read().decode("utf-8", errors="ignore")
                return "Bagalkot GIS Portal Backend" in body
    except Exception:
        pass
    return False

def choose_portal_port(preferred_port=None):
    """
    Uses `preferred_port` (env PORT or 5000) if free or already serving Bagalkot GIS;
    otherwise selects the next free port so unrelated local apps are not disrupted.
    """
    base_port = int(preferred_port or os.environ.get("PORT", 5000))
    if not is_port_in_use(base_port) or is_bagalkot_gis_running(base_port):
        return base_port
    for candidate in range(base_port + 1, base_port + 50):
        if not is_port_in_use(candidate) or is_bagalkot_gis_running(candidate):
            return candidate
    return base_port

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def print_banner(tunnel_url, local_ip, port=5000):
    pin = ACCESS_PIN
    direct_url = f"{tunnel_url}/?pin={pin}"
    print("\n" + "=" * 76)
    print("   BAGALKOT GIS URBAN SUITABILITY PORTAL — SECURE REMOTE ACCESS")
    print("   Department of Civil Engineering • Basaveshwar Engineering College")
    print("=" * 76)
    print("  STATUS: ACTIVE & PROTECTED")
    print("-" * 76)
    print(f"  [1] ANYWHERE WEB URL:       {tunnel_url}")
    print(f"  [2] 1-TAP UNLOCK WEB URL:   {direct_url}")
    print(f"  [3] AUTHORIZED ACCESS PIN:  {pin}")
    print("-" * 76)
    print(f"  [4] Local Web URL:          http://127.0.0.1:{port}/")
    print(f"  [5] Same Wi-Fi Web URL:     http://{local_ip}:{port}/")
    print("-" * 76)
    print("  HOW TO OPEN IN ANY WEB BROWSER:")
    print("  1. Open Chrome, Edge, Safari, or any browser.")
    print(f"  2. Visit: {tunnel_url}")
    print(f"  3. Enter Access PIN: {pin} and click 'Unlock Portal'.")
    print("     (Your browser session stays authenticated for 30 days.)")
    print("  OR simply open the 1-Tap Unlock URL above to unlock instantly!")
    print("=" * 76 + "\n")

    # Save URLs to easily copyable files
    with open(URL_FILE_TXT, "w", encoding="utf-8") as f:
        f.write(f"BAGALKOT GIS PORTAL — WEB ACCESS LINKS\n")
        f.write(f"Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"PUBLIC WEB URL:        {tunnel_url}\n")
        f.write(f"1-TAP UNLOCK URL:      {direct_url}\n")
        f.write(f"ACCESS PIN:            {pin}\n")
        f.write(f"SAME WI-FI URL:        http://{local_ip}:{port}/\n")
        f.write(f"LAPTOP LOCAL URL:      http://127.0.0.1:{port}/\n")

    with open(URL_FILE_HTML, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Bagalkot GIS Portal — Mobile Links</title>
    <style>
        body {{ font-family: -apple-system, sans-serif; background: #0f172a; color: #f8fafc; padding: 24px; text-align: center; }}
        .card {{ max-width: 500px; margin: 40px auto; background: #1e293b; padding: 30px; border-radius: 16px; border: 1px solid #334155; }}
        h1 {{ color: #10b981; font-size: 22px; margin-bottom: 8px; }}
        p {{ color: #94a3b8; font-size: 13px; line-height: 1.5; }}
        .btn {{ display: block; padding: 14px 20px; margin: 16px 0; background: #10b981; color: #fff; text-decoration: none; border-radius: 10px; font-weight: 700; font-size: 15px; }}
        .btn-sub {{ background: #3b82f6; }}
        .pin-box {{ background: #090d16; padding: 10px; border-radius: 8px; font-family: monospace; font-size: 18px; color: #34d399; margin: 14px 0; }}
    </style>
</head>
<body>
    <div class="card">
        <h1>Bagalkot GIS Portal</h1>
        <p>Your secure Cloudflare public tunnel is active!</p>
        <a class="btn" href="{direct_url}" target="_blank">Open Portal (1-Tap Unlock)</a>
        <a class="btn btn-sub" href="{tunnel_url}" target="_blank">Open Standard Login</a>
        <div class="pin-box">ACCESS PIN: {pin}</div>
        <p style="font-size: 11px; margin-top: 15px;">Send this link to your phone via WhatsApp, Email, or SMS.</p>
    </div>
</body>
</html>""")

def main():
    if not os.path.exists(CLOUDFLARED_EXE):
        print(f"[Error] cloudflared.exe not found at: {CLOUDFLARED_EXE}")
        sys.exit(1)

    flask_proc = None
    cloudflared_proc = None

    port = choose_portal_port()

    # Step 1: Ensure Flask application is running on `port`
    if not is_bagalkot_gis_running(port):
        print(f"[1/3] Starting Flask Backend on 0.0.0.0:{port} (debug=False)...")
        app_script = os.path.join(BASE_DIR, "app.py")
        env = os.environ.copy()
        env["FLASK_DEBUG"] = "False"
        env["PORT"] = str(port)
        flask_log = open(os.path.join(BASE_DIR, "flask_server.log"), "w", encoding="utf-8")
        flask_proc = subprocess.Popen(
            [PYTHON_EXE, app_script],
            cwd=BASE_DIR,
            env=env,
            stdout=flask_log,
            stderr=subprocess.STDOUT
        )
        # Wait up to 120 seconds for Flask to bind `port` (GIS datasets loading)
        for i in range(240):
            if is_bagalkot_gis_running(port):
                break
            if flask_proc.poll() is not None:
                print(f"[Error] Flask exited prematurely with code {flask_proc.returncode}.")
                sys.exit(1)
            time.sleep(0.5)
        if not is_bagalkot_gis_running(port):
            print(f"[Error] Flask failed to start on port {port} within 120s.")
            if flask_proc:
                flask_proc.kill()
            sys.exit(1)
        print(f"  -> Flask Backend successfully started on port {port}.")
    else:
        print(f"[1/3] Bagalkot GIS Flask Backend is already actively running on port {port}.")

    # Step 2: Launch Cloudflare Tunnel
    print(f"[2/3] Connecting secure Cloudflare Tunnel to http://127.0.0.1:{port}...")
    cmd = [CLOUDFLARED_EXE, "tunnel", "--url", f"http://127.0.0.1:{port}"]
    cloudflared_proc = subprocess.Popen(
        cmd,
        cwd=BASE_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )

    tunnel_url = None
    url_pattern = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")
    tunnel_log_path = os.path.join(BASE_DIR, "cloudflared_tunnel.log")
    startup_lines = []

    # Read output line-by-line until the tunnel URL is emitted
    start_time = time.time()
    while time.time() - start_time < 60:
        line = cloudflared_proc.stdout.readline()
        if not line:
            if cloudflared_proc.poll() is not None:
                break
            continue
        startup_lines.append(line)
        try:
            with open(tunnel_log_path, "a", encoding="utf-8") as f:
                f.write(line)
        except Exception:
            pass
        match = url_pattern.search(line)
        if match:
            candidate = match.group(0)
            if "api.trycloudflare.com" not in candidate:
                tunnel_url = candidate
                break

    if not tunnel_url:
        print("[Error] Failed to obtain Cloudflare tunnel URL within 60s timeout.")
        for l in startup_lines[-15:]:
            print("  [cloudflared]", l.rstrip())
        if cloudflared_proc:
            cloudflared_proc.kill()
        if flask_proc:
            flask_proc.kill()
        sys.exit(1)

    # Continuously drain cloudflared output in background to prevent OS pipe buffer exhaustion
    import threading

    def drain_cloudflared():
        try:
            with open(tunnel_log_path, "a", encoding="utf-8") as f:
                for log_line in cloudflared_proc.stdout:
                    f.write(log_line)
                    f.flush()
        except Exception:
            pass

    threading.Thread(target=drain_cloudflared, daemon=True).start()

    if flask_proc:
        def drain_flask():
            try:
                for _ in flask_proc.stdout:
                    pass
            except Exception:
                pass
        threading.Thread(target=drain_flask, daemon=True).start()

    # Step 3: Print Banner & Keep Running
    local_ip = get_local_ip()
    print_banner(tunnel_url, local_ip, port)

    def handle_exit(sig, frame):
        print("\nStopping Cloudflare Tunnel and services...")
        if cloudflared_proc:
            cloudflared_proc.terminate()
        if flask_proc:
            flask_proc.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_exit)
    signal.signal(signal.SIGTERM, handle_exit)

    try:
        while True:
            # Check if processes are alive
            if cloudflared_proc.poll() is not None:
                print("[Warning] Cloudflare Tunnel process terminated.")
                break
            time.sleep(2)
    except KeyboardInterrupt:
        handle_exit(None, None)

if __name__ == "__main__":
    main()
