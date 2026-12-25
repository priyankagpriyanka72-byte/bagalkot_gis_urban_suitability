import urllib.request
import json
import http.cookiejar

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}

# Main page
opener.open(urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps", headers=headers), timeout=15)

boundary_str = "----WebKitFormBoundary" + "7MA4YWxkTrZu0gW"
headers_post = dict(headers)
headers_post["Content-Type"] = f"multipart/form-data; boundary={boundary_str}"

# bagalakota: 1,1,5,2,598844 -> District: 2, Taluk: 5, Hobli: 1, Village: 1
body_vlg = [
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"District\"\r\n\r\n2\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Taluk\"\r\n\r\n5\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Hobli\"\r\n\r\n1\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Village\"\r\n\r\n1\r\n",
    f"--{boundary_str}--\r\n"
]
req1 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetVlgOnBhoCode", data="".join(body_vlg).encode("utf-8"), headers=headers_post)
with opener.open(req1, timeout=15) as res1:
    vlg_txt = res1.read().decode("utf-8", errors="ignore")
    print("Bagalakota GetVlgOnBhoCode status:", res1.status, "len:", len(vlg_txt))

empty_body = f"--{boundary_str}--\r\n".encode("utf-8")
req2 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnVlgSurveyNoData", data=empty_body, headers=headers_post)
with opener.open(req2, timeout=30) as res2:
    srvy_txt = res2.read().decode("utf-8", errors="ignore")
    print("Bagalakota FnVlgSurveyNoData status:", res2.status, "len:", len(srvy_txt))
    with open("scratch/bagalakota_bhoomi_survey.json", "w", encoding="utf-8") as f:
        f.write(srvy_txt)
    print("Snippet:", srvy_txt[:300])
