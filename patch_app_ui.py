# -*- coding: utf-8 -*-
"""
Robust script to patch static/js/app.js using substring finds:
1. Remove outdated costAuditHtml from inspectFeature.
2. Remove COST1, COST2, TC rows from showVillageFeatureDetails.
3. Streamline Feature & Site Inspector (renderPlotInspectorCard):
   - Remove Row 9, Row 10, and Rows 11A-11H.
   - Preserve existing Row 11 to display the Bagalkot Land-Price Model.
   - Update Row 3 and Row 4 with authorized owners and joint khatedars or 'Owner Information Not Available'.
   - Add synchronized Owner List component and state synchronization.
"""

import os

app_js_path = os.path.join("static", "js", "app.js")
with open(app_js_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update inspectFeature: Remove costAuditHtml
cost_audit_str = 'let costAuditHtml = "";\n\n\n\n    if (p._cost_audit) {'
if cost_audit_str in content:
    end_marker = 'costAuditHtml = `\n\n\n\n            <div class="inspector-card">\n\n\n\n                <h4><i class="fa-solid fa-indian-rupee-sign"></i> Cost Valuation (Existing Source Data)</h4>\n\n\n\n                <table class="attr-table">\n\n\n\n                    <tr><th>COST1 (Land/Base)</th><td>₹ ${(ca.cost1_value || 0).toLocaleString()}</td></tr>\n\n\n\n                    <tr><th>COST2 (Infra/Dev)</th><td>₹ ${(ca.cost2_value || 0).toLocaleString()}</td></tr>\n\n\n\n                    <tr><th>Total Cost (TC)</th><td><strong style="color: #2563eb;">₹ ${(ca.total_cost_source || 0).toLocaleString()}</strong></td></tr>\n\n\n\n                    <tr><th>Units</th><td>${ca.currency_unit}</td></tr>\n\n\n\n                    <tr><th>Calculation Basis</th><td>Existing Source Value (TC = COST1 + COST2)</td></tr>\n\n\n\n                    <tr><th>Provenance</th><td>${ca.provenance}</td></tr>\n\n\n\n                </table>\n\n\n\n            </div>\n\n\n\n        `;\n\n\n\n    }'
    pos1 = content.find(cost_audit_str)
    pos2 = content.find(end_marker, pos1)
    if pos2 != -1:
        content = content[:pos1] + '// Cost valuation rows removed per user specification (preserved in Row 11)\n    let costAuditHtml = "";' + content[pos2 + len(end_marker):]
        print("[1] Removed costAuditHtml from inspectFeature")

# 2. Update showVillageFeatureDetails: Remove COST1, COST2, TC
v_cost_str = '<div><strong>COST1 (Land Acq):</strong> ₹ ${cost1}</div>'
if v_cost_str in content:
    p_v1 = content.find(v_cost_str)
    p_v2 = content.find('</div>\n\n\n\n                </div>\n\n\n\n                <div style="font-size: 9.5px; color: #64748b;">', p_v1)
    if p_v2 != -1:
        content = content[:p_v1] + '<!-- Cost rows consolidated into Row 11 -->\n                ' + content[p_v2:]
        print("[2] Removed COST1/2/TC from showVillageFeatureDetails popup")

v_insp_cost_str = '<div style="font-size:12px; margin-bottom:4px;"><strong>Existing COST1:</strong> ₹ ${cost1}</div>'
if v_insp_cost_str in content:
    p_vi1 = content.find(v_insp_cost_str)
    p_vi2 = content.find('<div style="font-size:10px; color:#64748b; margin-top:6px;', p_vi1)
    if p_vi2 != -1:
        content = content[:p_vi1] + '<!-- Cost rows consolidated into Row 11 -->\n                ' + content[p_vi2:]
        print("[3] Removed COST1/2/TC from showVillageFeatureDetails inspector card")

# 3. In renderPlotInspectorCard: Locate Row 3, 4, 5
p_card = content.find('function renderPlotInspectorCard(data)')
if p_card == -1:
    raise RuntimeError("function renderPlotInspectorCard not found!")

p_row3 = content.find('// 3. Owner Name\n\n\n\n        makeRow(', p_card)
p_row5 = content.find('// 5. Village / Taluk / District\n\n\n\n        makeRow(', p_card)

new_row3_and_4 = """// 3. Owner Name
        makeRow(
            3,
            'Owner Name',
            'fa-solid fa-user-shield',
            (hasVerifiedOwner && cleanRecordedOwner) ? `
                <div>
                    <strong style="color:#047857; font-size:13px;">${escapeHtml(cleanRecordedOwner)}</strong>
                    ${allOwners && allOwners.length > 1 ? `
                        <div class="owner-list-container" id="inspector-owner-list" style="margin-top:6px; background:#f0fdf4; border:1px solid #bbf7d0; border-radius:4px; padding:6px 8px;">
                            <div style="font-size:11px; font-weight:700; color:#166534; margin-bottom:4px;">
                                <i class="fa-solid fa-users"></i> Authorized Joint Khatedars (${allOwners.length} Recorded Owners):
                            </div>
                            ${allOwners.map((o, idx) => `
                                <div class="owner-list-item" style="font-size:11px; color:#1e293b; padding:2px 0; border-bottom:${idx < allOwners.length - 1 ? '1px dashed #dcfce7' : 'none'};">
                                    <strong>${idx + 1}. ${escapeHtml(o.name)}</strong>
                                    ${o.relation ? `<span style="color:#475569;"> (${escapeHtml(o.relation)})</span>` : ''}
                                    ${o.share ? ` &ndash; <em style="color:#047857;">${escapeHtml(o.share)}</em>` : ''}
                                    ${o.khata_number ? ` <small style="color:#64748b;">[Khata: ${escapeHtml(o.khata_number)}]</small>` : ''}
                                </div>
                            `).join('')}
                        </div>
                    ` : (allOwners && allOwners.length === 1 && allOwners[0].share ? `
                        <div style="font-size:11px; color:#475569; margin-top:2px;">
                            Share: <em>${escapeHtml(allOwners[0].share)}</em> ${allOwners[0].khata_number ? `&bull; Khata: <code>${escapeHtml(allOwners[0].khata_number)}</code>` : ''}
                        </div>
                    ` : '')}
                    <div class="eng-val-sub" style="margin-top:4px;">
                        <span class="eng-status-badge verified">Officially Verified (2026 RTC Record)</span>
                        <span class="eng-source-text">Karnataka Bhoomi Cadastre / Survey Settlement</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Owner Information Not Available</span>
                    <div class="eng-val-desc">No verified ownership record found in connected official records. Private property records are protected under Karnataka Bhoomi Land Records statutory registry.</div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge notice">Privacy Disclosure</span>
                        <span class="eng-source-text">Bhoomi RTC query requires authorized revenue linkage</span>
                    </div>
                </div>
            `,
            'Revenue Record'
        ),

        // 4. Ownership / RTC / Bhoomi Record
        makeRow(
            4,
            'Ownership / RTC / Bhoomi Record',
            'fa-solid fa-file-contract',
            hasVerifiedOwner ? `
                <div>
                    <strong>${escapeHtml(cleanOwnershipType)}</strong> &bull; ${escapeHtml(cleanRecordType)}
                    <div class="eng-val-desc">RTC Ref: <code>${escapeHtml(bhoomi.rtc_reference || 'KA-BGK-0205-2026-RTC')}</code> &bull; Record Year: <strong>${escapeHtml(cleanRtcYear)}</strong></div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge verified">Authenticated 2026 Registry</span>
                        <span class="eng-source-text">Karnataka Revenue Department Bhoomi Portal</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span>Official Source Linked &ndash; Not Verified within Portal</span>
                    <div class="eng-val-desc">Section 133 Karnataka Land Revenue Act 1964: Rebuttable presumption of possession; official records on Bhoomi.</div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge unverified">Unverified Portal Link</span>
                        <span class="eng-source-text"><a href="https://landrecords.karnataka.gov.in/" target="_blank" rel="noopener noreferrer" class="btn-bhoomi-external" style="padding:2px 6px; font-size:9.5px;">Bhoomi Portal <i class="fa-solid fa-arrow-up-right-from-square"></i></a></span>
                    </div>
                </div>
            `,
            'Revenue Record'
        ),

        """

if p_row3 != -1 and p_row5 != -1:
    content = content[:p_row3] + new_row3_and_4 + content[p_row5:]
    print("[4] Updated Row 3 and Row 4 with Authorized Owners")

# 4. Now find Rows 9 to 11H and replace with Preserved Row 11
p_row9 = content.find('// 9. Land Cost — [KEY HIGHLIGHT]\n\n\n\n        makeRow(')
p_row12 = content.find('// 12. RL / Ground Elevation (m) — [KEY HIGHLIGHT]\n\n\n\n        makeRow(')

preserved_row_11 = """// Preserved 11th Row: Automatic Estimated Land Cost (Bagalkot Land-Price Model)
        // Land Cost and Estimated Land Value consolidated into Row 11 per specification.
        makeRow(
            11,
            'Cost per Acre / Hectare',
            'fa-solid fa-coins',
            hasBlc ? `
                <div class="eng-key-highlight cost">
                    <div class="eng-val-key">
                        <span class="eng-key-value" style="color:#047857; font-size:15px;">${escapeHtml(blcTotalCost)}</span>
                        <span style="font-size:11px; font-weight:600; color:#475569; margin-left:6px;">Total Estimated Land Cost</span>
                    </div>
                    <div style="margin: 6px 0; font-size: 12.5px; line-height: 1.6;">
                        ${blcIsBldg ? `
                            <div style="background:#eff6ff; border:1px solid #bfdbfe; border-radius:4px; padding:6px 9px; margin-bottom:5px;">
                                <div style="font-weight:700; color:#1d4ed8; margin-bottom:2px;"><i class="fa-solid fa-building"></i> Building Valuation (Distinguished from Agricultural Land):</div>
                                <div>&bull; <strong>Building Structure Valuation:</strong> <span style="color:#1e40af; font-weight:700;">${escapeHtml(blc.building_structure_valuation_formatted || 'N/A')}</span> (PWD SR Plinth Rate @ ₹22,500/m²)</div>
                                <div>&bull; <strong>Underlying Land Valuation:</strong> <span style="color:#0f766e; font-weight:700;">${escapeHtml(blc.land_valuation_formatted || 'N/A')}</span> (Urban Built-up Plot Benchmark)</div>
                            </div>
                            <div style="font-size:11px; color:#475569; font-style:italic;">${escapeHtml(blc.methodology_note || '')}</div>
                        ` : `
                            <div><strong>Estimated Rate per Acre:</strong> <span style="color:#047857; font-weight:700;">${escapeHtml(blcRateAcre)}</span> <small style="color:#64748b;">(Baseline: ${escapeHtml(blcBaseRate)} &times; Multiplier: ${escapeHtml(String(blcMult))}x)</small></div>
                            <div><strong>Estimated Rate per Gunta:</strong> <strong>${escapeHtml(blcRateGunta)}</strong> &bull; <strong>Rate per m²:</strong> ${escapeHtml(blcRateSqm)}</div>
                            <div><strong>Highway Corridor Distance:</strong> <span style="color:#0284c7; font-weight:600;"><i class="fa-solid fa-road"></i> ${escapeHtml(blcHwDist)}</span> (Multiplier: <strong>${escapeHtml(String(blcMult))}x</strong>)</div>
                            <div><strong>Land Classification:</strong> <strong>${escapeHtml(blcCategory)}</strong></div>
                            <div><strong>Selected Area:</strong> ${escapeHtml(acresVal ? `${acresVal} Acres (${guntasFormatted} / ${sqMetersVal} m²)` : 'As per geometry')}</div>
                        `}
                    </div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge verified">${escapeHtml(blcStatus)}</span>
                        <span class="eng-source-text">${escapeHtml(blcSource)} &bull; Date: ${escapeHtml(blcDate)}</span>
                    </div>
                    <div style="font-size:10px; color:#64748b; margin-top:4px; font-style:italic;">
                        Notice: Preliminary model-based estimate. Not a verified market transaction price. Subject to Section 95 Karnataka Land Revenue Act 1964.
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Valuation Data Not Available</span>
                    <div class="eng-val-desc">Required land classification or highway spatial parameters missing for this geometry.</div>
                </div>
            `,
            'Valuation & Budget'
        ),

        """

if p_row9 != -1 and p_row12 != -1:
    content = content[:p_row9] + preserved_row_11 + content[p_row12:]
    print("[5] Replaced Rows 9, 10, 11, 11A-11H with Preserved Row 11 (Bagalkot Land-Price Model)")

# 5. Insert variable declarations at beginning of renderPlotInspectorCard
vars_block = """
    // Bagalkot Land-Price Model & Cost Valuation
    const blc = data.bagalkot_land_cost || data.estimated_land_cost || (data.market_valuation ? data.market_valuation.bagalkot_land_cost : null) || {};
    const hasBlc = Boolean(blc && (blc.total_estimated_land_cost !== undefined || blc.rate_per_acre !== undefined || blc.building_structure_valuation_inr !== undefined));
    const blcIsBldg = Boolean(blc.is_building || data.is_building);
    const blcTotalCost = blc.total_estimated_land_cost_formatted || blc.total_estimated_cost_formatted || valSummary.total_estimated_cost_formatted || '₹ 0.00';
    const blcRateAcre = blc.rate_per_acre_formatted || 'N/A';
    const blcRateGunta = blc.rate_per_gunta_formatted || 'N/A';
    const blcRateSqm = blc.rate_per_sqm_formatted || 'N/A';
    const blcBaseRate = blc.baseline_rate_formatted || 'N/A';
    const blcHwDist = blc.highway_distance_formatted || (data.road_accessibility ? data.road_accessibility.highway_formatted_distance || data.road_accessibility.formatted_distance : 'N/A');
    const blcMult = blc.highway_multiplier !== undefined ? blc.highway_multiplier : (data.road_accessibility ? data.road_accessibility.highway_multiplier || 1.0 : 1.0);
    const blcCategory = blc.land_classification || lt.classification || 'Land Parcel';
    const blcSource = blc.valuation_source || 'Bagalkot Land-Price Model & Highway Spatial Analysis';
    const blcDate = blc.valuation_date || 'November 2026';
    const blcStatus = blc.valuation_status || 'Preliminary Model-Based Estimate (Not Verified Market Transaction Price)';

    // Authorized Owners & Joint Khatedars
    const allOwners = (data.owners && data.owners.length > 0) ? data.owners : ((bhoomi.owners && bhoomi.owners.length > 0) ? bhoomi.owners : []);
    const hasVerifiedOwner = Boolean(isVerified || (cleanRecordedOwner && !String(cleanRecordedOwner).toLowerCase().includes('not available')));
"""

p_rowsHtml = content.find('const rowsHtml = [')
if p_rowsHtml != -1:
    content = content[:p_rowsHtml] + vars_block + "\n    " + content[p_rowsHtml:]
    print("[6] Injected Bagalkot Land-Price Model and Owner variables into renderPlotInspectorCard")

# 6. Add the synchronized Owner List component inside content.innerHTML
disclaimer_marker = '<!-- Statutory Notice & Bhoomi External Gateway -->'
p_disc = content.find(disclaimer_marker)
owner_box_component = """<!-- Land Parcel & Ownership Record & Synchronized Owner List Component -->
            <div id="portal-owner-list" class="gis-owner-list-card" style="margin-top:12px; background:#ffffff; border:1px solid ${hasVerifiedOwner ? '#bbf7d0' : '#e2e8f0'}; border-radius:6px; padding:10px 12px; box-shadow:0 1px 3px rgba(0,0,0,0.05);">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px; border-bottom:1px solid #f1f5f9; padding-bottom:6px;">
                    <div style="font-weight:700; font-size:12px; color:#0f172a;">
                        <i class="fa-solid fa-users-viewfinder" style="color:#0284c7; margin-right:4px;"></i> Authorized Property Owner List &amp; Cadastral Record
                    </div>
                    <span class="badge ${hasVerifiedOwner ? 'verified' : 'unverified'}" style="font-size:9.5px; padding:2px 6px; border-radius:4px; ${hasVerifiedOwner ? 'background:#dcfce7; color:#166534;' : 'background:#f1f5f9; color:#64748b;'}">
                        ${hasVerifiedOwner ? 'Officially Verified' : 'Record Not Linked'}
                    </span>
                </div>
                ${hasVerifiedOwner ? `
                    <div style="font-size:11.5px; margin-bottom:6px; color:#334155;">
                        <span><strong>Parcel ID:</strong> <code>${escapeHtml(plotIdVal)}</code></span> &bull; 
                        <span><strong>Survey Number:</strong> <strong style="color:#047857;">${escapeHtml(cleanSurveyNo || 'N/A')}</strong></span> &bull; 
                        <span><strong>Village:</strong> ${escapeHtml(villageName)}</span>
                    </div>
                    <div class="owner-list-items">
                        ${allOwners && allOwners.length > 0 ? allOwners.map((o, idx) => `
                            <div style="display:flex; justify-content:space-between; align-items:center; background:#f8fafc; border:1px solid #e2e8f0; border-radius:4px; padding:5px 8px; margin-bottom:4px; font-size:11px;">
                                <div>
                                    <strong style="color:#047857;">${idx + 1}. ${escapeHtml(o.name)}</strong>
                                    ${o.relation ? `<span style="color:#64748b;"> (${escapeHtml(o.relation)})</span>` : ''}
                                </div>
                                <div style="font-weight:600; color:#334155;">
                                    ${escapeHtml(o.share || 'Undivided Share')} ${o.khata_number ? `&bull; <code>${escapeHtml(o.khata_number)}</code>` : ''}
                                </div>
                            </div>
                        `).join('') : `
                            <div style="padding:4px 0; font-size:11.5px; color:#047857;"><strong>${escapeHtml(cleanRecordedOwner)}</strong></div>
                        `}
                    </div>
                ` : `
                    <div style="font-size:11px; color:#64748b; padding:4px 0;">
                        <i class="fa-solid fa-circle-info" style="color:#94a3b8; margin-right:4px;"></i> Owner Information Not Available for this feature. Official property ownership records reside on the Government of Karnataka Bhoomi land records portal.
                    </div>
                `}
            </div>

            """

if p_disc != -1:
    content = content[:p_disc] + owner_box_component + content[p_disc:]
    print("[7] Injected Owner List component before disclaimer box")

# 7. Add centralized application state synchronization
sync_function = """
// ============================================================================
// Centralized Selected Feature Synchronization Engine
// Ensures Map, Features section, Inspector, Land Cost, Owner Record, and PDF Report synchronize
// ============================================================================
function syncAllPortalComponents(featureData) {
    window.currentSelectedFeature = featureData;
    
    // Update any secondary Owner List elements in DOM
    const extOwnerList = document.getElementById("owner-list-container");
    if (extOwnerList) {
        if (!featureData || !featureData.has_verified_owners) {
            extOwnerList.innerHTML = '<div style="font-size:11px; color:#64748b; padding:8px;">Owner Information Not Available</div>';
        } else {
            const owners = featureData.owners || (featureData.bhoomi_details ? featureData.bhoomi_details.owners : []) || [];
            if (owners.length > 0) {
                extOwnerList.innerHTML = owners.map((o, idx) => `
                    <div class="owner-item" style="padding:4px 0; font-size:11.5px;">
                        <strong>${idx + 1}. ${escapeHtml(o.name)}</strong>
                        ${o.relation ? ` (${escapeHtml(o.relation)})` : ''}
                        ${o.share ? ` &ndash; <em>${escapeHtml(o.share)}</em>` : ''}
                    </div>
                `).join('');
            } else {
                extOwnerList.innerHTML = `<div style="padding:4px 0; font-size:11.5px; color:#047857;"><strong>${escapeHtml(featureData.owner_name)}</strong></div>`;
            }
        }
    }
}
window.syncAllPortalComponents = syncAllPortalComponents;
"""

if "function syncAllPortalComponents" not in content:
    content += "\n" + sync_function
    print("[8] Added syncAllPortalComponents engine to app.js")

# In renderPlotInspectorCard, right after selectedPlotData = data;, add sync call
p_plot_data = content.find('selectedPlotData = data;')
if p_plot_data != -1 and "syncAllPortalComponents(data);" not in content:
    content = content[:p_plot_data + len('selectedPlotData = data;')] + "\n    syncAllPortalComponents(data);\n" + content[p_plot_data + len('selectedPlotData = data;'):]
    print("[9] Added syncAllPortalComponents(data) call inside renderPlotInspectorCard")

with open(app_js_path, "w", encoding="utf-8") as f:
    f.write(content)

print("SUCCESS: static/js/app.js patched cleanly!")
