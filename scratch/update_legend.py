with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

gw_legend_block = '''                    <!-- ISRO NRSC Bhuvan Ground Water Prospects Legend -->
                    <div style="border-top:1px solid #e2e8f0; margin-top:6px; padding-top:6px;">
                        <div style="font-size:10px; font-weight:700; color:#1e293b; text-transform:uppercase; margin-bottom:3px; display:flex; justify-content:space-between; align-items:center;">
                            <span>Groundwater Prospects (Bhuvan GWIS)</span>
                            <span style="font-size:9px; color:#0284c7; background:#e0f2fe; padding:1px 5px; border-radius:3px; font-weight:700;">1:50,000 RGNDWM</span>
                        </div>
                        <div style="font-size:9px; color:#64748b; margin-bottom:5px;">
                            Source: <strong>ISRO NRSC Bhuvan Bhujal & CGWB</strong> | VIBGYOR Hydrogeology
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #0284c7; border-color: #0369a1;"></span>
                            <div class="legend-text">
                                <span class="legend-name">High / Excellent Prospect (200 - 300+ LPM)</span>
                                <span class="legend-cost">Valley Fill Alluvium / Canal Seepage</span>
                            </div>
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #0ea5e9; border-color: #0284c7;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Good to High Prospect (150 - 300 LPM)</span>
                                <span class="legend-cost">Weathered Plateau/Pediplain under Canal Command</span>
                            </div>
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #0d9488; border-color: #0f766e;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Good / Moderate to Good (100 - 200 LPM)</span>
                                <span class="legend-cost">Moderately Weathered Pediplain (PPM)</span>
                            </div>
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #10b981; border-color: #059669;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Moderate Prospect (50 - 120 LPM)</span>
                                <span class="legend-cost">Shallow Weathered Pediplain (PPS)</span>
                            </div>
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #f59e0b; border-color: #d97706;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Moderate to Low Prospect (30 - 75 LPM)</span>
                                <span class="legend-cost">Dissected Plateau / Thin Regolith</span>
                            </div>
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #f43f5e; border-color: #e11d48;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Low / Poor Prospect (15 - 45 LPM)</span>
                                <span class="legend-cost">Pediment-Inselberg Complex / High Runoff</span>
                            </div>
                        </div>
                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #dc2626; border-color: #b91c1c;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Poor / Very Low Prospect (&lt; 15 LPM)</span>
                                <span class="legend-cost">Structural Hills &amp; Linear Ridges (Runoff Zone)</span>
                            </div>
                        </div>
                    </div>'''

norm_html = html.replace("\r\n", "\n")
target_needle = 'id="legend-count-lulc_other">--</strong> parcels in village &bull; Teal</span>\n                            </div>\n                        </div>\n                    </div>'

if target_needle in norm_html:
    norm_html = norm_html.replace(target_needle, target_needle + "\n" + gw_legend_block)
    with open("templates/index.html", "w", encoding="utf-8") as f:
        f.write(norm_html)
    print("Successfully added gw_legend_block to templates/index.html")
else:
    print("target_needle not found in normalized html")
