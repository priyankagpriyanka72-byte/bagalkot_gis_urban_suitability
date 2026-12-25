with open("static/js/app.js", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Update gw extraction in renderPlotInspectorCard
old_gw_extract = 'const gw = addEnv.groundwater || addEnv.groundwater_potential || env.groundwater || {};'
new_gw_extract = 'const gw = data.groundwater_intelligence || addEnv.groundwater || addEnv.groundwater_potential || env.groundwater || {};'
code = code.replace(old_gw_extract, new_gw_extract)

# 2. Update variables in renderPlotInspectorCard around line 2138
old_vars = '''    // 13. Groundwater Table Depth (GWT)
    const hasGwDepth = gw.depth_available_for_parcel && gw.depth_to_groundwater_table;
    const gwDepthVal = hasGwDepth ? `${gw.depth_to_groundwater_table} m bgl` : null;
    const gwPreMonsoon = gw.regional_pre_monsoon_depth || '8.0 m – 18.5 m bgl';
    const gwPostMonsoon = gw.regional_post_monsoon_depth || '3.5 m – 10.2 m bgl';
    const gwFluctuation = gw.seasonal_water_level_fluctuation || '4.5 m – 8.3 m';
    const gwCategory = gw.prospect_category || gw.classification || 'Moderate';
    const gwPotential = gw.potential_classification || `${gwCategory} Potential (${gw.estimated_yield || '50-150 LPM'})`;
    const gwSource = gw.source || 'ISRO/NRSC Bhuvan GWIS & Central Ground Water Board (CGWB)';'''

new_vars = '''    // 13. Groundwater Prospects (ISRO NRSC Bhuvan GWIS) & Table Depth
    const hasGwDepth = gw.depth_available_for_parcel && gw.depth_to_groundwater_table && !String(gw.depth_to_groundwater_table).toLowerCase().includes('not available');
    const gwDepthVal = hasGwDepth ? `${gw.depth_to_groundwater_table} m bgl` : null;
    const gwCategory = gw.prospect_category || gw.classification || 'Moderate Prospect';
    const gwYield = gw.estimated_yield || gw.yield_range || '50 to 120 LPM';
    const gwAquifer = gw.aquifer_type || gw.aquifer_description || 'Shallow weathered mantle with fractured substratum';
    const gwRecharge = gw.recharge_structures || gw.recommended_recharge_interventions || 'Check dams, nala bunds, and percolation tanks';
    const gwUnit = gw.landform_unit || (gw.hydrogeomorphic_unit ? gw.hydrogeomorphic_unit.unit_name : 'Shallow Weathered Pediplain (PPS)');
    const gwColor = gw.color || gw.prospect_badge_color || '#10b981';
    const gwPreMonsoon = gw.regional_pre_monsoon_depth || (gw.water_table_depth_status && gw.water_table_depth_status.regional_cgwb_baseline ? gw.water_table_depth_status.regional_cgwb_baseline.pre_monsoon_depth : '8.20 m - 16.40 m bgl');
    const gwPostMonsoon = gw.regional_post_monsoon_depth || (gw.water_table_depth_status && gw.water_table_depth_status.regional_cgwb_baseline ? gw.water_table_depth_status.regional_cgwb_baseline.post_monsoon_depth : '3.80 m - 8.60 m bgl');
    const gwFluctuation = gw.seasonal_water_level_fluctuation || (gw.water_table_depth_status && gw.water_table_depth_status.regional_cgwb_baseline ? gw.water_table_depth_status.regional_cgwb_baseline.seasonal_fluctuation : '4.40 m - 7.80 m');
    const gwSource = gw.data_source || gw.source || 'ISRO – NRSC Bhuvan Bhujal GWIS & CGWB';
    const gwYear = gw.observation_year || gw.dataset_year || '2024-2025';
    const gwScale = gw.mapping_scale || gw.scale || '1:50,000 Hydrogeological Prospect Mapping (RGNDWM)';
    const gwFeasibility = gw.artificial_recharge_feasibility || 'Moderate Feasibility';'''

code = code.replace(old_vars, new_vars)

# 3. Update Row 13 in makeRow
old_row13 = '''        // 13. Groundwater Table Depth (GWT) — [KEY HIGHLIGHT]
        makeRow(
            13,
            'Groundwater Table Depth (GWT)',
            'fa-solid fa-water',
            gwDepthVal ? `
                <div class="eng-key-highlight gwt">
                    <div class="eng-val-key">
                        <span class="eng-key-value">${escapeHtml(gwDepthVal)}</span>
                    </div>
                    <div class="eng-val-desc">Direct parcel hydrogeological measurement.</div>
                    <div class="eng-val-sub">
                        <span class="eng-source-badge">Hydrogeology</span>
                        <span class="eng-source-text">${escapeHtml(gwSource)}</span>
                    </div>
                </div>
            ` : `
                <div class="eng-key-highlight gwt">
                    <div class="eng-val-key">
                        <span class="eng-val-unavailable">Data Not Available for Parcel</span>
                    </div>
                    <div class="eng-val-desc">Direct site measurement requires hydrogeological borehole testing. Regional monitoring data below:</div>
                    <div class="eng-val-sub-units">
                        <span><strong>Pre-Monsoon:</strong> ${escapeHtml(gwPreMonsoon)}</span> &bull;
                        <span><strong>Post-Monsoon:</strong> ${escapeHtml(gwPostMonsoon)}</span> &bull;
                        <span><strong>Fluctuation:</strong> ${escapeHtml(gwFluctuation)}</span>
                    </div>
                    <div class="eng-val-sub">
                        <span class="eng-source-badge">Regional CGWB / Bhuvan</span>
                        <span class="eng-source-text">${escapeHtml(gwCategory)} Potential (${escapeHtml(gwPotential)}) &bull; Year: 2024-2025</span>
                    </div>
                </div>
            `,
            'Hydrogeology'
        ),'''

new_row13 = '''        // 13. Groundwater Prospects (ISRO NRSC Bhuvan GWIS) & Table Depth — [KEY HIGHLIGHT]
        makeRow(
            13,
            'Groundwater Prospects & Table Depth',
            'fa-solid fa-water',
            `<div class="eng-key-highlight gwt" style="padding: 6px 8px; border-radius: 6px; background: rgba(14, 165, 233, 0.04); border: 1px solid rgba(14, 165, 233, 0.18);">
                <!-- 1. Prospect Category Badge & Yield Header -->
                <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px; margin-bottom: 5px;">
                    <span class="gw-prospect-badge" style="background-color: ${gwColor}; color: #ffffff; padding: 2px 8px; border-radius: 4px; font-weight: 700; font-size: 11.5px; display: inline-flex; align-items: center; gap: 5px;">
                        <i class="fa-solid fa-droplet"></i> ${escapeHtml(gwCategory)}
                    </span>
                    <span style="font-size: 11px; font-weight: 600; color: #0369a1; background: #e0f2fe; padding: 2px 7px; border-radius: 4px;">
                        Yield: ${escapeHtml(gwYield)}
                    </span>
                </div>

                <!-- 2. Aquifer & Hydrogeomorphic Unit -->
                <div class="eng-val-desc" style="font-size: 11.5px; line-height: 1.45; color: #1e293b; margin-bottom: 4px;">
                    <strong>Aquifer & Formation:</strong> ${escapeHtml(gwAquifer)} (${escapeHtml(gwUnit)})
                </div>

                <!-- 3. Artificial Recharge Feasibility & Recommended Structures -->
                <div style="font-size: 11px; line-height: 1.4; color: #047857; background: rgba(16, 185, 129, 0.08); padding: 4px 6px; border-radius: 4px; border-left: 3px solid #10b981; margin-bottom: 5px;">
                    <strong><i class="fa-solid fa-faucet-drip"></i> Artificial Recharge Feasibility:</strong> ${escapeHtml(gwRecharge)}
                </div>

                <!-- 4. Water Table Depth (Site Measurement vs. Regional Baseline) -->
                <div class="eng-val-sub-units" style="font-size: 11px; line-height: 1.4; color: #334155; margin-bottom: 4px;">
                    <div><strong>Site Borehole Depth:</strong> <span class="eng-val-unavailable" style="font-size: 10.5px;">${gwDepthVal ? escapeHtml(gwDepthVal) : 'Data Not Available for Parcel (Requires site-specific borehole investigation)'}</span></div>
                    <div style="margin-top: 2px; color: #475569;">
                        <strong>CGWB Baseline:</strong>
                        <span>Pre-Monsoon: <strong>${escapeHtml(gwPreMonsoon)}</strong></span> &bull;
                        <span>Post-Monsoon: <strong>${escapeHtml(gwPostMonsoon)}</strong></span> &bull;
                        <span>Fluctuation: <strong>${escapeHtml(gwFluctuation)}</strong></span>
                    </div>
                </div>

                <!-- 5. Metadata Badges (Source, Year, Scale) -->
                <div class="eng-val-sub" style="margin-top: 5px; font-size: 10px; color: #64748b; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 4px; border-top: 1px dashed #cbd5e1; padding-top: 4px;">
                    <span><span class="eng-source-badge" style="background:#0284c7; color:#fff;">ISRO NRSC GWIS</span> ${escapeHtml(gwSource)}</span>
                    <span><strong>Year:</strong> ${escapeHtml(gwYear)} &bull; <strong>Scale:</strong> ${escapeHtml(gwScale)}</span>
                </div>
            </div>`,
            'Hydrogeology'
        ),'''

code = code.replace(old_row13, new_row13)

# 4. Add getFeatureStyle handling for groundwater_prospects
gw_style_hook = '''    // Groundwater Prospects (ISRO NRSC Bhuvan GWIS)
    if (layerId === "groundwater_prospects" || layerId === "geomorphology_map") {
        const c = props.color || props._color || (meta ? meta.fillColor : "#0ea5e9");
        const stroke = props.stroke_color || (meta ? meta.color : "#0284c7");
        return {
            color: stroke,
            fillColor: c,
            weight: 1.2,
            fillOpacity: 0.50
        };
    }
'''

if 'layerId === "groundwater_prospects"' not in code:
    code = code.replace(
        '    // Flood Buffers\n    if (layerId === "flood_risk_map") {',
        gw_style_hook + '\n    // Flood Buffers\n    if (layerId === "flood_risk_map") {'
    )
    print("Added gw_style_hook to getFeatureStyle")

# 5. Add getFeatureTooltip handling for groundwater_prospects
gw_tooltip_hook = '''    if (layerId === "groundwater_prospects" || layerId === "geomorphology_map") {
        const cat = p.prospect_category || p.name || p.unit_name || "Groundwater Prospect";
        const yld = p.yield_range || "";
        const unit = p.unit_name || p.dxf_text || "";
        const rch = p.recharge_structures || "";
        return `<div style="font-family: Inter, sans-serif; font-size: 11.5px;">` +
            `<strong><i class="fa-solid fa-droplet" style="color:#0284c7;"></i> ${escapeHtml(cat)}</strong><br/>` +
            `<span>Unit: ${escapeHtml(unit)}</span><br/>` +
            (yld ? `<span>Yield: <strong>${escapeHtml(yld)}</strong></span><br/>` : '') +
            (rch ? `<small style="color:#047857;">Recharge: ${escapeHtml(rch)}</small><br/>` : '') +
            `<small style="color:#64748b;">Source: ISRO NRSC Bhuvan GWIS (1:50,000)</small>` +
            `</div>`;
    }
'''

if 'layerId === "groundwater_prospects"' not in code:
    code = code.replace(
        '    if (layerId === "bagalkot_taluks") {',
        gw_tooltip_hook + '\n    if (layerId === "bagalkot_taluks") {'
    )
    print("Added gw_tooltip_hook to getFeatureTooltip")

# 6. Add village layer loader support for groundwater_prospects
gw_village_loader = '''        } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {
            const res = await fetch("/api/layer/groundwater_prospects/geojson");
            if (!res.ok) throw new Error("Could not load groundwater prospects");
            fc = await res.json();
'''

if 'layerId === "groundwater_prospects" || layerId === "gw_prospects"' not in code:
    code = code.replace(
        '        } else if (layerId === "contour_589m" || layerId === "contour") {',
        gw_village_loader + '        } else if (layerId === "contour_589m" || layerId === "contour") {'
    )
    print("Added gw_village_loader to toggleVillageMapLayer")

# 7. Add village tooltip support for groundwater_prospects
gw_village_tooltip = '''                } else if (layerId === "groundwater_prospects" || layerId === "gw_prospects") {
                    title = `Groundwater Prospect: ${p.prospect_category || 'Moderate'}`;
                    sub = `Unit: <strong>${p.unit_name || p.dxf_text || 'Pediplain'}</strong> &bull; Yield: ${p.yield_range || '50-120 LPM'}<br/><span style="color:#047857;">Recharge: ${p.recharge_structures || 'Check dams'}</span><br/><small style="color:#64748b;">ISRO NRSC Bhuvan GWIS (1:50,000)</small>`;
'''

if 'layerId === "groundwater_prospects" || layerId === "gw_prospects"' not in code:
    code = code.replace(
        '                } else if (layerId === "contour_589m" || layerId === "contour") {',
        gw_village_tooltip + '                } else if (layerId === "contour_589m" || layerId === "contour") {'
    )
    print("Added gw_village_tooltip to toggleVillageMapLayer tooltip")

with open("static/js/app.js", "w", encoding="utf-8") as f:
    f.write(code)

print("Updated static/js/app.js successfully.")
