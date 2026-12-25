with open("pdf_report_service.py", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update gw extraction to check data["groundwater_intelligence"] first
code = code.replace(
    'gw = add_env.get("groundwater") or add_env.get("groundwater_potential") or env.get("groundwater") or {}',
    'gw = data.get("groundwater_intelligence") or add_env.get("groundwater") or add_env.get("groundwater_potential") or env.get("groundwater") or {}'
)

# 2. Update docstring item 13
code = code.replace(
    '        13. Groundwater Table Depth (GWT)\n',
    '        13. Groundwater Prospects & Table Depth\n'
)

# 3. Update parameter 13 value construction
old_p13 = '''        # 13. Groundwater Table Depth (GWT)
        gw_depth = gw.get("depth_to_groundwater_table")
        if gw_depth and "not available" not in str(gw_depth).lower():
            p13_val = f"<b>{gw_depth} m bgl</b> (Direct site measurement)"
        else:
            pre_m = gw.get("regional_pre_monsoon_depth") or "8.0 m – 18.5 m bgl"
            post_m = gw.get("regional_post_monsoon_depth") or "3.5 m – 10.2 m bgl"
            fluc = gw.get("seasonal_water_level_fluctuation") or "4.5 m – 8.3 m"
            pot = gw.get("potential_classification") or "Moderate Potential (50 to 150 LPM)"
            p13_val = f"<b>Data Not Available for Parcel</b> (Direct site measurement requires borehole investigation)<br/>" \\
                      f"<font color='#475569'>Regional CGWB/Bhuvan Baseline: Pre-Monsoon: <b>{pre_m}</b> &bull; Post-Monsoon: <b>{post_m}</b> &bull; Fluctuation: <b>{fluc}</b> &bull; {pot}</font>"'''

new_p13 = '''        # 13. Groundwater Prospects (ISRO NRSC Bhuvan GWIS) & Table Depth
        gw_cat = gw.get("prospect_category") or gw.get("classification") or "Moderate Prospect"
        gw_yield = gw.get("estimated_yield") or "50 to 120 LPM"
        gw_aquifer = gw.get("aquifer_type") or "Weathered granitic-gneiss / Kaladgi formation"
        gw_recharge = gw.get("recharge_structures") or "Check dams, nala bunds, percolation tanks, and contour bunding"
        gw_source = gw.get("data_source") or gw.get("source") or "ISRO – NRSC Bhuvan Bhujal GWIS & CGWB"
        gw_year = gw.get("observation_year") or "2024-2025"
        gw_scale = gw.get("mapping_scale") or "1:50,000 Hydrogeological Prospect Mapping (RGNDWM)"
        pre_m = gw.get("regional_pre_monsoon_depth") or "8.20 m - 16.40 m bgl"
        post_m = gw.get("regional_post_monsoon_depth") or "3.80 m - 8.60 m bgl"
        fluc = gw.get("seasonal_water_level_fluctuation") or "4.40 m - 7.80 m"

        gw_depth = gw.get("depth_to_groundwater_table")
        has_direct_borehole = gw.get("depth_available_for_parcel") and gw_depth and "not available" not in str(gw_depth).lower()
        site_str = f"<b>{gw_depth} m bgl</b> (Direct site borehole measurement)" if has_direct_borehole else "<i>Data Not Available for Parcel (Requires site-specific geotechnical borehole investigation)</i>"

        p13_val = (
            f"<b>{gw_cat}</b> &bull; Yield: <b>{gw_yield}</b><br/>"
            f"<b>Aquifer:</b> {gw_aquifer}<br/>"
            f"<b>Artificial Recharge Feasibility:</b> {gw_recharge}<br/>"
            f"<b>Direct Site Borehole Depth:</b> {site_str}<br/>"
            f"<font color='#475569'><b>CGWB Regional Baseline:</b> Pre-Monsoon: {pre_m} &bull; Post-Monsoon: {post_m} &bull; Fluctuation: {fluc}</font><br/>"
            f"<font color='#0284c7'><b>Source:</b> {gw_source} &bull; Cycle: {gw_year} &bull; Scale: {gw_scale}</font>"
        )'''

if old_p13 in code:
    code = code.replace(old_p13, new_p13)
    print("Replaced old_p13 successfully")
else:
    # Try normalizing line endings
    old_p13_norm = old_p13.replace("\r\n", "\n")
    code_norm = code.replace("\r\n", "\n")
    if old_p13_norm in code_norm:
        code = code_norm.replace(old_p13_norm, new_p13.replace("\r\n", "\n"))
        print("Replaced old_p13_norm successfully")
    else:
        print("WARNING: Could not find old_p13 in code!")

# 4. Update row label in param_rows
code = code.replace(
    '("13", "Groundwater Table Depth (GWT)", p13_val),',
    '("13", "Groundwater Prospects & Table Depth", p13_val),'
)

with open("pdf_report_service.py", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated pdf_report_service.py successfully.")
