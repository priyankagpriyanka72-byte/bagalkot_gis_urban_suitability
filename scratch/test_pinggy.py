import subprocess, time, re, urllib.request

# Run pinggy with empty input and capture output
cmd = [
    "ssh.exe", "-T", "-p", "443",
    "-o", "StrictHostKeyChecking=no",
    "-o", "PubkeyAuthentication=no",
    "-o", "ServerAliveInterval=25",
    "-R0:127.0.0.1:5000",
    "a.pinggy.io"
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
# Wait a few seconds reading output
start = time.time()
urls = []
out_lines = []
while time.time() - start < 12:
    line = proc.stdout.readline()
    if not line:
        if proc.poll() is not None:
            break
        continue
    out_lines.append(line.strip())
    m = re.findall(r"https://[^\s]+\.pinggy\.[^\s]+", line)
    if m:
        urls.extend(m)
        break

print("Output lines:", out_lines[:10])
print("Detected Pinggy URLs:", urls)
if urls:
    test_url = urls[0] + "/api/health"
    try:
        r = urllib.request.urlopen(test_url, timeout=10)
        print("HTTP Test:", test_url, "->", r.status, r.read().decode()[:200])
    except Exception as e:
        print("HTTP Test ERR:", e)
proc.terminate()
