with open("templates/index.html", "r", encoding="utf-8") as f:
    html = f.read()

# 1. Add Groundwater Prospects to Quick Layers Menu (vbar-layers-menu)
vbar_target = '<label class="vbar-layer-chk"><input type="checkbox" id="vchk-geomorphology" onchange="toggleVillageMapLayer(\'geomorphology\', this.checked)"> <span>Geomorphology Landforms</span></label>'
vbar_replacement = vbar_target + '\n                            <label class="vbar-layer-chk"><input type="checkbox" id="vchk-groundwater_prospects" onchange="toggleVillageMapLayer(\'groundwater_prospects\', this.checked)"> <span class="vpill-dot" style="background:#0284c7;"></span> <span><strong>Groundwater Prospects (Bhuvan GWIS)</strong></span></label>'

if vbar_target in html and 'id="vchk-groundwater_prospects"' not in html:
    html = html.replace(vbar_target, vbar_replacement)
    print("Added vchk-groundwater_prospects to quick layers menu")

# 2. Add Groundwater Prospects to Floating Village Layer Panel (vpanel-layers-list)
vpanel_target = '''                        <label class="vpanel-layer-item">
                            <div class="vpanel-item-left">
                                <span class="vpanel-color-dot geomorphology"></span>
                                <div class="vpanel-text-group">
                                    <span class="vpanel-layer-name">Geomorphology Landforms</span>
                                    <span class="vpanel-layer-file">GEOMORPHOLOGY.shp &bull; GSI / KSRSAC</span>
                                </div>
                            </div>
                            <input type="checkbox" class="vpanel-toggle-input" id="vpanel-chk-geomorphology" onchange="toggleVillageMapLayer('geomorphology', this.checked)">
                        </label>'''

vpanel_replacement = vpanel_target + '''
                        <label class="vpanel-layer-item">
                            <div class="vpanel-item-left">
                                <span class="vpanel-color-dot" style="background-color: #0284c7; width: 10px; height: 10px; border-radius: 50%; display: inline-block;"></span>
                                <div class="vpanel-text-group">
                                    <span class="vpanel-layer-name">Groundwater Prospects (Bhuvan GWIS)</span>
                                    <span class="vpanel-layer-file">ISRO NRSC Bhujal GWIS &bull; 1:50k RGNDWM Hydrogeology</span>
                                </div>
                            </div>
                            <input type="checkbox" class="vpanel-toggle-input" id="vpanel-chk-groundwater_prospects" onchange="toggleVillageMapLayer('groundwater_prospects', this.checked)">
                        </label>'''

if vpanel_target in html and 'id="vpanel-chk-groundwater_prospects"' not in html:
    html = html.replace(vpanel_target, vpanel_replacement)
    print("Added vpanel-chk-groundwater_prospects to floating village layer panel")

# 3. Add Groundwater Prospects to Map Floating Legend
legend_target = '''                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #15803d; border-color: #14532d;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Vegetation / Forest <small style="color:#64748b;">(Scrub, Plantation, Forest)</small></span>
                                <span class="legend-cost"><strong id="legend-count-lulc_forest">--</strong> parcels in village &bull; Forest Green</span>
                            </div>
                        </div>'''

gw_legend_block = '''                        <div class="legend-row">
                            <span class="legend-swatch" style="background-color: #15803d; border-color: #14532d;"></span>
                            <div class="legend-text">
                                <span class="legend-name">Vegetation / Forest <small style="color:#64748b;">(Scrub, Plantation, Forest)</small></span>
                                <span class="legend-cost"><strong id="legend-count-lulc_forest">--</strong> parcels in village &bull; Forest Green</span>
                            </div>
                        </div>

                    <!-- ISRO NRSC Bhuvan Ground Water Prospects Legend -->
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

if legend_target in html and 'Groundwater Prospects (Bhuvan GWIS)' not in html:
    html = html.replace(legend_target, gw_legend_block)
    print("Added Groundwater Prospects to floating legend")

with open("templates/index.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Updated templates/index.html successfully.")
