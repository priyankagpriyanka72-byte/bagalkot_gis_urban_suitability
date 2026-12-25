import urllib.request
import urllib.parse
import http.cookiejar
import json

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}

# 1. Main page
req0 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps", headers=headers)
with opener.open(req0, timeout=15) as res0:
    print("Page visited, code:", res0.status)

boundary_str = "----WebKitFormBoundary" + "7MA4YWxkTrZu0gW"
headers_post = dict(headers)
headers_post["Content-Type"] = f"multipart/form-data; boundary={boundary_str}"

# 2. GetVlgOnBhoCode for Muchakhandi ('15,1,5,2,598862')
# District: 2, Taluk: 5, Hobli: 1, Village: 15
body_vlg = [
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"District\"\r\n\r\n2\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Taluk\"\r\n\r\n5\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Hobli\"\r\n\r\n1\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Village\"\r\n\r\n15\r\n",
    f"--{boundary_str}--\r\n"
]
req1 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetVlgOnBhoCode", data="".join(body_vlg).encode("utf-8"), headers=headers_post)
with opener.open(req1, timeout=15) as res1:
    vlg_txt = res1.read().decode("utf-8", errors="ignore")
    print("GetVlgOnBhoCode status:", res1.status)
    print("GetVlgOnBhoCode text len:", len(vlg_txt))
    print("GetVlgOnBhoCode text snippet:", vlg_txt[:300])

# 3. Call FnVlgSurveyNoData to get survey parcels!
empty_body = f"--{boundary_str}--\r\n".encode("utf-8")
req2 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnVlgSurveyNoData", data=empty_body, headers=headers_post)
with opener.open(req2, timeout=25) as res2:
    srvy_txt = res2.read().decode("utf-8", errors="ignore")
    print("\nFnVlgSurveyNoData status:", res2.status)
    print("FnVlgSurveyNoData text len:", len(srvy_txt))
    with open("scratch/muchakhandi_bhoomi_survey.json", "w", encoding="utf-8") as f:
        f.write(srvy_txt)
    print("FnVlgSurveyNoData snippet:", srvy_txt[:600])
