import urllib.request
import uuid

img_path = r"C:\Users\VAISHNAVI\.gemini\antigravity\brain\9e89d49b-91f1-41ce-a551-9319b803571e\bagalkot_gis_portal_qr.png"
boundary = uuid.uuid4().hex
with open(img_path, "rb") as f:
    data = f.read()

body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="file"; filename="qr.png"\r\n'
    f"Content-Type: image/png\r\n\r\n"
).encode("utf-8") + data + f"\r\n--{boundary}--\r\n".encode("utf-8")

req = urllib.request.Request(
    "https://api.qrserver.com/v1/read-qr-code/",
    data=body,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}
)
with urllib.request.urlopen(req, timeout=15) as res:
    print(res.read().decode("utf-8"))
