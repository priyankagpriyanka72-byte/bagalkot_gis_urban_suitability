import urllib.request, re

url = "https://rdservices.karnataka.gov.in/echawadi/"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
with urllib.request.urlopen(req, timeout=15) as res:
    html = res.read().decode("utf-8", errors="ignore")
    print("e-Chawadi length:", len(html))
    has_captcha = "captcha" in html.lower()
    has_login = "password" in html.lower() or "login" in html.lower()
    print("Has captcha mentions:", has_captcha, "Has login/password mentions:", has_login)
    urls = sorted(set(re.findall(r'/echawadi/[A-Za-z0-9_/\-]+', html, re.I)))
    print("e-Chawadi endpoints:", urls[:25])
    # Also inspect BhoomiMaps FnGetVillageHisaaBoundary vs FnVlgSurveyNoData
    import json, glob
    for p in sorted(glob.glob("data/cadastral/geojson_villages/*.geojson")):
        with open(p, "r", encoding="utf-8") as f:
            fc = json.load(f)
        feats = fc.get("features", [])
        hissas = set(str(ft["properties"].get("hissa", "*")) for ft in feats)
        print(f"  {p}: {len(feats)} parcels, sample hissas: {sorted(hissas)[:6]}")
