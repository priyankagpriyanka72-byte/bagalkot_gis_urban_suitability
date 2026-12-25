import urllib.request
import urllib.parse
import http.cookiejar
import json
import pyproj

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://rdservices.karnataka.gov.in/BhoomiMaps",
    "X-Requested-With": "XMLHttpRequest"
}

# 1. Establish session
req0 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps", headers=headers)
with opener.open(req0, timeout=15) as res0:
    print("Page visited, code:", res0.status)
    cookies = {c.name: c.value for c in cj}
    print("Cookies:", cookies)

# 2. Coordinates for Muchakhandi
lat = 16.147569
lon = 75.656947
t = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32643", always_xy=True)
utm_x, utm_y = t.transform(lon, lat)
print(f"UTM: x={utm_x}, y={utm_y}")

boundary_str = "----WebKitFormBoundary" + "7MA4YWxkTrZu0gW"
body_parts = [
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Lat\"\r\n\r\n{lat}\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Long\"\r\n\r\n{lon}\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"pointx\"\r\n\r\n{utm_x}\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"pointy\"\r\n\r\n{utm_y}\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Opoint\"\r\n\r\n43N\r\n",
    f"--{boundary_str}\r\nContent-Disposition: form-data; name=\"Boundary\"\r\n\r\nV\r\n",
    f"--{boundary_str}--\r\n"
]
body_bytes = "".join(body_parts).encode("utf-8")

headers_post = dict(headers)
headers_post["Content-Type"] = f"multipart/form-data; boundary={boundary_str}"

req1 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/GetVlgOnLatLong", data=body_bytes, headers=headers_post)
with opener.open(req1, timeout=15) as res1:
    vlg_res = res1.read().decode("utf-8", errors="ignore")
    print("GetVlgOnLatLong status:", res1.status)
    print("GetVlgOnLatLong text snippet:", vlg_res[:300])

# 3. FnVlgSurveyNoData
empty_body = f"--{boundary_str}--\r\n".encode("utf-8")
req2 = urllib.request.Request("https://rdservices.karnataka.gov.in/BhoomiMaps/Default/FnVlgSurveyNoData", data=empty_body, headers=headers_post)
with opener.open(req2, timeout=20) as res2:
    srvy_res = res2.read().decode("utf-8", errors="ignore")
    print("FnVlgSurveyNoData status:", res2.status)
    print("FnVlgSurveyNoData length:", len(srvy_res))
    print("FnVlgSurveyNoData snippet:", srvy_res[:500])
