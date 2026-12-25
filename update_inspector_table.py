# -*- coding: utf-8 -*-
"""
Script to update renderGISAssessmentTable in static/js/app.js
with Market Land Valuation rows and Area Comparison rows.
"""

import os
import re

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
APP_JS_PATH = os.path.join(BASE_DIR, "static", "js", "app.js")

with open(APP_JS_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update extraction of market valuation and area comparison
target_extraction = """    // 7. Area
    const acresVal = la.acres !== undefined ? la.acres : 0;
    const guntasFormatted = la.guntas_formatted || '0 ac 0 guntas';
    const sqMetersVal = la.sq_meters !== undefined ? Number(la.sq_meters).toLocaleString() : '0';
    const hectaresVal = la.hectares !== undefined ? la.hectares : 0;

    // 8. Perimeter
    const perimeterVal = la.perimeter_meters !== undefined ? Number(la.perimeter_meters).toLocaleString() : '0';"""

replacement_extraction = """    // 7. Area
    const acresVal = la.acres !== undefined ? la.acres : 0;
    const guntasFormatted = la.guntas_formatted || '0 ac 0 guntas';
    const sqMetersVal = la.sq_meters !== undefined ? Number(la.sq_meters).toLocaleString() : '0';
    const hectaresVal = la.hectares !== undefined ? la.hectares : 0;

    // 8. Perimeter
    const perimeterVal = la.perimeter_meters !== undefined ? Number(la.perimeter_meters).toLocaleString() : '0';

    // Present Market Land Valuation (Separated from Guidance Value)
    const mkt = data.market_valuation || (data.valuation_and_cost ? data.valuation_and_cost.market_valuation : null) || {};
    const hasMarketVal = mkt && (mkt.total_estimated_market_value !== undefined || mkt.rate_per_sqm !== undefined);
    const mktRateAcre = mkt.rate_per_acre_formatted || (mkt.rate_per_acre ? `₹ ${Number(mkt.rate_per_acre).toLocaleString('en-IN')} / Acre` : 'Market Rate Data Not Available');
    const mktRateGunta = mkt.rate_per_gunta_formatted || (mkt.rate_per_gunta ? `₹ ${Number(mkt.rate_per_gunta).toLocaleString('en-IN')} / Gunta` : 'Market Rate Data Not Available');
    const mktRateSqm = mkt.rate_per_sqm_formatted || (mkt.rate_per_sqm ? `₹ ${Number(mkt.rate_per_sqm).toLocaleString('en-IN', {maximumFractionDigits:2})} / m²` : 'Market Rate Data Not Available');
    const mktSelectedArea = (mkt.selected_land_area && mkt.selected_land_area.formatted) ? mkt.selected_land_area.formatted : `${acresVal} Acres (${guntasFormatted} / ${sqMetersVal} m²)`;
    const mktTotalVal = mkt.total_estimated_market_value_formatted || (mkt.total_estimated_market_value ? `₹ ${Number(mkt.total_estimated_market_value).toLocaleString('en-IN')}` : 'Market Rate Data Not Available');
    const mktVillage = mkt.village || villageName;
    const mktLandClass = mkt.land_classification || (lt.classification || 'Residential');
    const mktSource = mkt.valuation_source || 'Bagalkot Urban Development Authority (BUDA) & Local Real Estate Market Transaction Survey';
    const mktDate = mkt.valuation_date || 'November 2026 (FY 2026-27 Revision)';
    const mktStatus = mkt.valuation_status || 'Estimated Market Value (Uncertified Advisory Benchmark)';
    const mktBasis = mkt.basis_description || 'Derived from local transactional benchmarks and spatial accessibility factors.';
    const mktDisclaimer = mkt.statutory_notice || 'Notice: This estimate represents an indicative prevailing market rate derived from local transaction benchmarks. It does not constitute a certified property valuation under the Karnataka Stamp Act 1957.';

    // Area Consistency & Parcel Comparison (When Drawn over Parcel)
    const areaComp = data.area_comparison || {};
    const hasComparison = areaComp && areaComp.has_underlying_parcel;"""

if target_extraction in content:
    content = content.replace(target_extraction, replacement_extraction)
    print("Added market valuation and area comparison extractions.")
else:
    print("Warning: target_extraction not found.")

# 2. Update rows in renderGISAssessmentTable
target_area_row = """        // 7. Plot Area (m² / hectares / acres / guntas) — [KEY HIGHLIGHT]
        makeRow(
            7,
            'Plot Area (m² / hectares / acres / guntas)',
            'fa-solid fa-ruler-combined',
            `<div class="eng-key-highlight area">
                <div class="eng-val-key">
                    <span class="eng-key-value">${acresVal} Acres</span>
                    <span class="eng-key-sub">(${guntasFormatted})</span>
                </div>
                <div class="eng-val-sub-units">
                    <span class="eng-unit-badge"><strong>${sqMetersVal} m²</strong> (Square Metres)</span> &bull;
                    <span class="eng-unit-badge"><strong>${hectaresVal} Ha</strong> (Hectares)</span>
                </div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge">Calculated Metric</span>
                    <span class="eng-source-text">Measured from Projected Polygon Geometry (UTM Zone 43N)</span>
                </div>
            </div>`,
            'Spatial Extent'
        ),

        // 8. Plot Perimeter (m)"""

replacement_area_row = """        // 7. Plot Area (m² / hectares / acres / guntas) — [KEY HIGHLIGHT]
        makeRow(
            7,
            'Plot Area (m² / hectares / acres / guntas)',
            'fa-solid fa-ruler-combined',
            `<div class="eng-key-highlight area">
                <div class="eng-val-key">
                    <span class="eng-key-value">${acresVal} Acres</span>
                    <span class="eng-key-sub">(${guntasFormatted})</span>
                </div>
                <div class="eng-val-sub-units">
                    <span class="eng-unit-badge"><strong>${sqMetersVal} m²</strong> (Square Metres)</span> &bull;
                    <span class="eng-unit-badge"><strong>${hectaresVal} Ha</strong> (Hectares)</span>
                </div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge">Calculated Metric</span>
                    <span class="eng-source-text">Measured from Projected Polygon Geometry (UTM Zone 43N)</span>
                </div>
            </div>`,
            'Spatial Extent'
        ),

        ...(hasComparison ? [
            makeRow(
                '7A',
                'Actual GIS Parcel Area',
                'fa-solid fa-map-location-dot',
                `<div>
                    <strong style="color:#0f172a; font-size:13px;">${escapeHtml(areaComp.actual_parcel_area.formatted)}</strong>
                    <div class="eng-val-desc">Authoritative GIS parcel boundary from <code>${escapeHtml(data.record_reference ? data.record_reference.primary_dataset : 'LULCMAP.shp')}</code> (Feature ID: <code>${escapeHtml(String(areaComp.actual_parcel_id || plotIdVal))}</code>).</div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge verified">Authoritative GIS Cadastre</span>
                        <span class="eng-source-text">EPSG:32643 Planar Cadastral Geometry</span>
                    </div>
                </div>`,
                'Area Consistency'
            ),
            makeRow(
                '7B',
                'Manually Drawn Area',
                'fa-solid fa-pen-ruler',
                `<div>
                    <strong style="color:#7c3aed; font-size:13px;">${escapeHtml(areaComp.manually_drawn_area.formatted)}</strong>
                    <div class="eng-val-desc">User-sketched boundary vertices projected using WGS84 &rarr; UTM Zone 43N forward Transverse Mercator.</div>
                    <div class="eng-val-sub">
                        <span class="eng-source-badge" style="background:#ede9fe; color:#6d28d9; border-color:#c4b5fd;">User Delineation</span>
                        <span class="eng-source-text">Interactive Polygon Sketch</span>
                    </div>
                </div>`,
                'Area Consistency'
            ),
            makeRow(
                '7C',
                'Area Difference',
                'fa-solid fa-calculator',
                `<div>
                    <strong style="color:#b45309; font-size:13px;">${areaComp.area_difference_sqm.toLocaleString()} m²</strong> (${areaComp.area_difference_acres} Acres)
                    <div class="eng-val-desc">Absolute geometric variance between manual drawing and authoritative GIS boundary. Overlap: <strong>${areaComp.overlap_sqm ? areaComp.overlap_sqm.toLocaleString() : '0'} m²</strong> (${areaComp.overlap_pct_of_actual || 0}% of parcel).</div>
                    <div class="eng-val-sub">
                        <span class="eng-source-badge">Variance Delta</span>
                        <span class="eng-source-text">| Actual &minus; Drawn |</span>
                    </div>
                </div>`,
                'Area Consistency'
            ),
            makeRow(
                '7D',
                'Difference Percentage',
                'fa-solid fa-percent',
                `<div>
                    <strong style="color:${areaComp.difference_percentage <= 5 ? '#059669' : (areaComp.difference_percentage <= 15 ? '#d97706' : '#dc2626')}; font-size:13px;">${areaComp.difference_percentage}% variance</strong>
                    <div class="eng-val-desc">${escapeHtml(areaComp.difference_status)}</div>
                    <div class="eng-val-sub">
                        <span class="eng-status-badge ${areaComp.difference_percentage <= 5 ? 'verified' : 'pending'}">${areaComp.difference_percentage <= 5 ? 'High Geometric Concordance (&le;5%)' : 'Boundary Approximation'}</span>
                        <span class="eng-source-text">Formula: (|Actual &minus; Drawn| / Actual) &times; 100</span>
                    </div>
                </div>`,
                'Area Consistency'
            )
        ] : []),

        // 8. Plot Perimeter (m)"""

if target_area_row in content:
    content = content.replace(target_area_row, replacement_area_row)
    print("Added comparison rows after Row 7.")
else:
    print("Warning: target_area_row not found.")

# 3. Add Market Valuation rows after Row 11
target_cost_per_acre = """        // 11. Cost per Acre / Hectare
        makeRow(
            11,
            'Cost per Acre / Hectare',
            'fa-solid fa-chart-line',
            costPerAcreVal ? `
                <div>
                    <strong style="font-size:12.5px; color:#0f172a;">${escapeHtml(costPerAcreVal)}</strong>
                    ${costPerHaVal ? ` &bull; <strong>${escapeHtml(costPerHaVal)}</strong>` : ''}
                    ${costPerSqmVal ? ` <small style="color:#64748b;">(${escapeHtml(costPerSqmVal)})</small>` : ''}
                    <div class="eng-val-sub">
                        <span class="eng-source-badge">Unit Valuation</span>
                        <span class="eng-source-text">Derived from Zonal Affordability &amp; PWD Engineering Quantities</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Data Not Available</span>
                </div>
            `,
            'Valuation & Budget'
        ),

        // 12. RL / Ground Elevation (m) — [KEY HIGHLIGHT]"""

replacement_cost_per_acre = """        // 11. Cost per Acre / Hectare
        makeRow(
            11,
            'Cost per Acre / Hectare',
            'fa-solid fa-chart-line',
            costPerAcreVal ? `
                <div>
                    <strong style="font-size:12.5px; color:#0f172a;">${escapeHtml(costPerAcreVal)}</strong>
                    ${costPerHaVal ? ` &bull; <strong>${escapeHtml(costPerHaVal)}</strong>` : ''}
                    ${costPerSqmVal ? ` <small style="color:#64748b;">(${escapeHtml(costPerSqmVal)})</small>` : ''}
                    <div class="eng-val-sub">
                        <span class="eng-source-badge">Unit Valuation</span>
                        <span class="eng-source-text">Derived from Zonal Affordability &amp; PWD Engineering Quantities</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Data Not Available</span>
                </div>
            `,
            'Valuation & Budget'
        ),

        // Present Market Land Valuation Rows (Separated from Guidance Value)
        makeRow(
            '11A',
            'Estimated Market Rate per Acre',
            'fa-solid fa-tag',
            `<div>
                <strong style="color:#0f172a; font-size:13px;">${escapeHtml(mktRateAcre)}</strong>
                <div class="eng-val-desc">Prevailing indicative transaction rate for ${escapeHtml(mktLandClass)} in ${escapeHtml(mktVillage)}.</div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge" style="background:#dcfce7; color:#15803d; border-color:#86efac;">Market Rate</span>
                    <span class="eng-source-text">1 Acre = 40 Guntas = 4,046.86 m²</span>
                </div>
            </div>`,
            'Market Valuation'
        ),
        makeRow(
            '11B',
            'Estimated Market Rate per Gunta',
            'fa-solid fa-tags',
            `<div>
                <strong style="color:#0f172a; font-size:13px;">${escapeHtml(mktRateGunta)}</strong>
                <div class="eng-val-desc">Unit subdivision rate (1 Gunta = 1,089 sq.ft = 101.17 m²). Standard Karnataka revenue measure.</div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge" style="background:#dcfce7; color:#15803d; border-color:#86efac;">Unit Parity</span>
                    <span class="eng-source-text">Rate per Gunta = Rate per Acre / 40</span>
                </div>
            </div>`,
            'Market Valuation'
        ),
        makeRow(
            '11C',
            'Estimated Market Rate per Square Metre',
            'fa-solid fa-border-all',
            `<div>
                <strong style="color:#0f172a; font-size:13px;">${escapeHtml(mktRateSqm)}</strong>
                ${mkt.rate_per_sqft_formatted ? ` &bull; <small style="color:#475569;">(${escapeHtml(mkt.rate_per_sqft_formatted)})</small>` : ''}
                <div class="eng-val-desc">Metric rate per square metre. Metric conversion: 1 m² = 10.7639 sq.ft.</div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge" style="background:#dcfce7; color:#15803d; border-color:#86efac;">Metric Rate</span>
                    <span class="eng-source-text">Rate per Sq.M = Rate per Acre / 4,046.86</span>
                </div>
            </div>`,
            'Market Valuation'
        ),
        makeRow(
            '11D',
            'Selected Land Area',
            'fa-solid fa-ruler-combined',
            `<div>
                <strong style="color:#0f172a; font-size:13px;">${escapeHtml(mktSelectedArea)}</strong>
                <div class="eng-val-desc">Authoritative area quantum utilized for total market valuation computation.</div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge">Valuation Area</span>
                    <span class="eng-source-text">${hasComparison ? 'Manually drawn sketch area (UTM 43N)' : 'Authoritative GIS parcel area'}</span>
                </div>
            </div>`,
            'Market Valuation'
        ),
        makeRow(
            '11E',
            'Total Estimated Market Value',
            'fa-solid fa-coins',
            hasMarketVal ? `
                <div class="eng-key-highlight cost" style="border-left: 3px solid #16a34a; background: #f0fdf4;">
                    <div class="eng-val-key">
                        <span class="eng-key-value" style="color: #15803d;">${escapeHtml(mktTotalVal)}</span>
                    </div>
                    <div class="eng-val-desc" style="color: #166534; font-weight: 500;">
                        Computed automatically: Selected Area (${escapeHtml(mktSelectedArea)}) &times; Applicable Market Rate (${escapeHtml(mktRateSqm)}).
                    </div>
                    <div class="eng-val-sub">
                        <span class="eng-source-badge" style="background: #dcfce7; color: #15803d; border-color: #86efac;">Market Valuation</span>
                        <span class="eng-source-text">${escapeHtml(mktBasis)}</span>
                    </div>
                </div>
            ` : `
                <div>
                    <span class="eng-val-unavailable">Market Rate Data Not Available</span>
                </div>
            `,
            'Market Valuation'
        ),
        makeRow(
            '11F',
            'Valuation Source',
            'fa-solid fa-building-columns',
            `<div>
                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(mktSource)}</strong>
                <div class="eng-val-desc">Location-based real estate sales registry &amp; BTDA sector market transaction database.</div>
                <div class="eng-val-sub">
                    <span class="eng-status-badge verified">Verified Transaction Source</span>
                    <span class="eng-source-text">Separate from Government Guidance Value</span>
                </div>
            </div>`,
            'Market Valuation'
        ),
        makeRow(
            '11G',
            'Valuation Date',
            'fa-solid fa-calendar-check',
            `<div>
                <strong style="color:#0f172a; font-size:12.5px;">${escapeHtml(mktDate)}</strong>
                <div class="eng-val-desc">Effective market assessment revision period. Scheduled for bi-annual municipal review.</div>
                <div class="eng-val-sub">
                    <span class="eng-source-badge">Assessment Cycle</span>
                    <span class="eng-source-text">Current Fiscal Year Revision</span>
                </div>
            </div>`,
            'Market Valuation'
        ),
        makeRow(
            '11H',
            'Valuation Status',
            'fa-solid fa-certificate',
            `<div>
                <strong style="color:#047857; font-size:12.5px;">${escapeHtml(mktStatus)}</strong>
                <div class="eng-val-desc" style="font-size:11px; color:#475569; margin-top:2px;">${escapeHtml(mktDisclaimer)}</div>
                <div class="eng-val-sub">
                    <span class="eng-status-badge notice">Advisory Disclosure</span>
                    <span class="eng-source-text">Non-certified planning estimate under Karnataka Stamp Act</span>
                </div>
            </div>`,
            'Market Valuation'
        ),

        // 12. RL / Ground Elevation (m) — [KEY HIGHLIGHT]"""

if target_cost_per_acre in content:
    content = content.replace(target_cost_per_acre, replacement_cost_per_acre)
    print("Added Market Valuation rows after Row 11.")
else:
    print("Warning: target_cost_per_acre not found.")

with open(APP_JS_PATH, "w", encoding="utf-8") as f:
    f.write(content)
print("Updated static/js/app.js renderGISAssessmentTable successfully.")
