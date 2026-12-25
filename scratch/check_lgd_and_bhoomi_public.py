import json, sys, urllib.request, http.cookiejar
sys.path.insert(0, ".")
from village_service import VillageService
import config

vs = VillageService(config.DATA_DIR)
with open("scratch/bhoomi_bagalkot_villages.json", "r", encoding="utf-8") as f:
    bhm = json.load(f)

by_lgd = {}
for item in bhm:
    parts = item["vlgcode"].split(",")
    if len(parts) >= 5:
        by_lgd[parts[4].strip()] = item

matched = 0
unmatched = []
mapping = {}
for k, v in vs.villages.items():
    lgd = str(v.get("lgd_code") or "").strip()
    if lgd and lgd in by_lgd:
        matched += 1
        mapping[v["name"]] = by_lgd[lgd]
    else:
        unmatched.append((v["name"], lgd, v.get("bhoomi_code")))

print(f"Total study villages: {len(vs.villages)}")
print(f"Matched by lgd_code in BhoomiMaps: {matched}")
print(f"Unmatched count: {len(unmatched)}, sample: {unmatched[:10]}")

# Save full LGD-to-Bhoomi code mapping into data/cadastral/bhoomi_village_codes.json
with open("data/cadastral/bhoomi_village_codes.json", "w", encoding="utf-8") as f:
    json.dump(mapping, f, indent=2)
print("Saved data/cadastral/bhoomi_village_codes.json")

# Check public BhoomiMaps endpoints for Muchakhandi Survey 31 & 88 (no CAPTCHA/login bypass!)
cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps", "X-Requested-With": "XMLHttpRequest"}
opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps", headers=headers), timeout=15)

boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
h_post = dict(headers)
h_post["Content-Type"] = f"multipart/form-data; boundary={boundary}"

# Select Muchakhandi in session
body_vlg = (
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"District\"\r\n\r\n2\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Taluk\"\r\n\r\n5\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Hobli\"\r\n\r\n1\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Village\"\r\n\r\n15\r\n"
    f"--{boundary}--\r\n"
).encode("utf-8")
opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetVlgOnBhoCode", data=body_vlg, headers=h_post), timeout=15)

# Check GetSurnoc for Survey 88
body_sur = (
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Dist\"\r\n\r\n2\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Taluk\"\r\n\r\n5\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Hobli\"\r\n\r\n1\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Village\"\r\n\r\n15\r\n"
    f"--{boundary}\r\nContent-Disposition: form-data; name=\"Surveyno\"\r\n\r\n88\r\n"
    f"--{boundary}--\r\n"
).encode("utf-8")
with opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetSurnoc", data=body_sur, headers=h_post), timeout=15) as r:
    print("GetSurnoc (Sy 88):", r.read().decode("utf-8", errors="ignore")[:300])

# Check FnGetVillageHisaaBoundary length
with opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnGetVillageHisaaBoundary", data=b"", headers=h_post), timeout=20) as r:
    h_txt = r.read().decode("utf-8", errors="ignore")
    print("FnGetVillageHisaaBoundary len:", len(h_txt), "snippet:", h_txt[:250])

# Check Echawadi public endpoint on BhoomiMaps for Sy 88
h_json = dict(headers)
h_json["Content-Type"] = "application/json; charset=utf-8"
mut_payload = json.dumps({"paramObj": {"Dist": "2", "Taluk": "5", "Hobli": "1", "Village": "15", "LgdVillage": "598862", "ServeyNo": "88"}}).encode("utf-8")
with opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Echawadi/GetActiveCasesofMutationStsonSrveyno", data=mut_payload, headers=h_json), timeout=15) as r:
    print("Mutation status endpoint:", r.read().decode("utf-8", errors="ignore")[:300])
