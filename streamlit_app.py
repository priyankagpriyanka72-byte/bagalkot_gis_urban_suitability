"""
Bagalkot GIS Urban Suitability & Land Availability Portal — Streamlit Deployment App
Deployable on Streamlit Community Cloud (share.streamlit.io) directly from GitHub.
Uses the exact existing backend services (GISService, CadastralService, BhoomiService,
ValuationService, GroundwaterService, HydrodynamicFloodService, FeaturePDFReportService)
while keeping app.py (Flask) completely intact.
"""

import json
import html
import folium
from folium.plugins import Draw
import streamlit as st
from streamlit_folium import st_folium

import config
from gis_service import GISService
from pdf_report_service import FeaturePDFReportService


st.set_page_config(
    page_title="Bagalkot GIS Urban Suitability & Land Availability Portal",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource(show_spinner="Loading Bagalkot GIS datasets & 16,486+ BhoomiMaps cadastral parcels...")
def load_services():
    gis = GISService()
    pdf_svc = FeaturePDFReportService()
    return gis, pdf_svc


def init_session_state():
    defaults = {
        "authenticated": False,
        "selected_village": None,
        "selected_lat": None,
        "selected_lon": None,
        "preferred_parcel_id": None,
        "selected_plot": None,
        "drawn_analysis": None,
        "show_surrounding_boundaries": False,
        "map_center": list(config.DEFAULT_MAP_CENTER),
        "map_zoom": 12,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def check_authentication():
    pin_param = st.query_params.get("pin", "")
    if pin_param and str(pin_param).strip() == str(config.ACCESS_PIN):
        st.session_state.authenticated = True

    if st.session_state.authenticated:
        return True

    st.markdown(
        """
        <div style="max-width:520px;margin:2.5rem auto 1rem auto;padding:1.75rem;border-radius:14px;
                    border:1px solid #cbd5e1;background:linear-gradient(135deg,#0f2454 0%,#1e3a8a 100%);color:#fff;">
            <h2 style="margin:0 0 0.35rem 0;font-size:1.35rem;">Bagalkot GIS Urban Suitability Portal</h2>
            <p style="margin:0;font-size:0.9rem;color:#cbd5e1;">
                Basaveshwar Engineering College, Bagalkote &bull; Civil Engineering Department
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col_l, col_c, col_r = st.columns([1, 1.4, 1])
    with col_c:
        with st.form("pin_unlock_form"):
            pin_input = st.text_input("Enter Access PIN (default: 756534)", type="password", placeholder="756534")
            submitted = st.form_submit_button("Unlock GIS Portal", use_container_width=True, type="primary")
            if submitted:
                if pin_input.strip() == str(config.ACCESS_PIN):
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("Invalid Access PIN. Please enter the authorized portal PIN.")
    return False


def select_plot_at(gis, lat, lon, preferred_parcel_id=None):
    st.session_state.selected_lat = float(lat)
    st.session_state.selected_lon = float(lon)
    st.session_state.preferred_parcel_id = preferred_parcel_id
    with st.spinner("Identifying genuine cadastral survey parcel, valuation & groundwater telemetry..."):
        data = gis.identify_plot(lat, lon, preferred_parcel_id=preferred_parcel_id)
    st.session_state.selected_plot = data
    if data and data.get("found"):
        v_name = data.get("village_name")
        if v_name and v_name != "Bagalkot Study Area":
            st.session_state.selected_village = v_name
        st.session_state.map_center = [float(lat), float(lon)]
        st.session_state.map_zoom = max(st.session_state.map_zoom, 16)


def _format_inr(val):
    if val is None:
        return "Valuation Data Not Available"
    try:
        n = float(val)
        if n >= 1e7:
            return f"₹ {n/1e7:,.2f} Crores (₹ {n:,.0f})"
        if n >= 1e5:
            return f"₹ {n/1e5:,.2f} Lakhs (₹ {n:,.0f})"
        return f"₹ {n:,.0f}"
    except Exception:
        return str(val)


def build_map(gis, basemap_mode, show_zones):
    fmap = folium.Map(
        location=st.session_state.map_center,
        zoom_start=st.session_state.map_zoom,
        min_zoom=7,
        max_zoom=21,
        control_scale=True,
        tiles=None,
    )

    basemap_specs = {
        "Street Map (OpenStreetMap)": {
            "tiles": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            "attr": "&copy; OpenStreetMap contributors",
            "name": "Street Map (OSM)",
            "max_native_zoom": 19,
        },
        "Street Map (Esri World Street)": {
            "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
            "attr": "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ, USGS, TomTom",
            "name": "Street Map (Esri)",
            "max_native_zoom": 19,
        },
        "CARTO Voyager (Street)": {
            "tiles": "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
            "attr": "&copy; OpenStreetMap contributors &copy; CARTO",
            "name": "CARTO Voyager",
            "max_native_zoom": 19,
        },
        "Satellite Imagery": {
            "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            "attr": "Tiles &copy; Esri &mdash; Source: Esri, Maxar, Earthstar Geographics",
            "name": "Satellite Imagery",
            "max_native_zoom": 19,
        },
    }

    selected_spec = basemap_specs.get(basemap_mode, basemap_specs["Street Map (OpenStreetMap)"])
    folium.TileLayer(
        tiles=selected_spec["tiles"],
        attr=selected_spec["attr"],
        name=selected_spec["name"],
        overlay=False,
        control=False,
        max_zoom=21,
        max_native_zoom=selected_spec["max_native_zoom"],
    ).add_to(fmap)

    # Automatic client-side tile failover in Streamlit Folium iframe if primary tiles fail
    fallback_script = folium.Element(
        """
        <script>
        (function() {
            function attachStreamlitTileFailover() {
                for (var key in window) {
                    if (key.indexOf("map_") === 0 && window[key] && typeof window[key].eachLayer === "function") {
                        var lmap = window[key];
                        var switched = false;
                        lmap.eachLayer(function(layer) {
                            if (layer instanceof L.TileLayer && !layer._bgkFailoverAttached) {
                                layer._bgkFailoverAttached = true;
                                var errCount = 0;
                                var loadCount = 0;
                                layer.on("tileload", function() { loadCount += 1; errCount = 0; });
                                layer.on("tileerror", function() {
                                    errCount += 1;
                                    if (!switched && errCount >= 4 && loadCount === 0) {
                                        switched = true;
                                        var fallback = L.tileLayer(
                                            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
                                            { maxNativeZoom: 19, maxZoom: 21, attribution: "Tiles &copy; Esri" }
                                        );
                                        fallback.addTo(lmap);
                                        fallback.bringToBack();
                                    }
                                });
                            }
                        });
                    }
                }
            }
            setTimeout(attachStreamlitTileFailover, 400);
            setTimeout(attachStreamlitTileFailover, 1500);
        })();
        </script>
        """
    )
    fmap.get_root().html.add_child(fallback_script)

    village_name = st.session_state.selected_village
    plot_data = st.session_state.selected_plot

    # 1. Active village boundary outline (transparent fill)
    if village_name:
        try:
            v_geo = gis.get_village_boundary_geojson(village_name)
            if v_geo and v_geo.get("features"):
                folium.GeoJson(
                    v_geo,
                    name=f"Village Boundary ({village_name})",
                    style_function=lambda _: {
                        "color": "#1d4ed8",
                        "weight": 3,
                        "fill": False,
                        "fillOpacity": 0.0,
                    },
                ).add_to(fmap)
        except Exception:
            pass

    # 2. Optional village Urban Zones overlay
    if village_name and show_zones:
        try:
            z_path = gis.get_village_layer_cache_path(village_name, "urban_zones")
            if z_path:
                with open(z_path, "r", encoding="utf-8") as f:
                    z_geo = json.load(f)
                zone_colors = {
                    7400000: ("#dc2626", "#ef4444"),
                    7200000: ("#c2410c", "#ea580c"),
                    8000000: ("#15803d", "#16a34a"),
                    7600000: ("#7e22ce", "#9333ea"),
                }
                folium.GeoJson(
                    z_geo,
                    name="Urban Affordability Zones",
                    style_function=lambda feat: {
                        "color": zone_colors.get((feat.get("properties") or {}).get("TC"), ("#475569", "#64748b"))[0],
                        "fillColor": zone_colors.get((feat.get("properties") or {}).get("TC"), ("#475569", "#64748b"))[1],
                        "weight": 1.2,
                        "fillOpacity": 0.35,
                    },
                ).add_to(fmap)
        except Exception:
            pass

    # 3. Optional Surrounding Survey Boundaries (Default OFF until user switches ON)
    if st.session_state.show_surrounding_boundaries:
        cad_fc = None
        if plot_data and plot_data.get("found") and st.session_state.selected_lat is not None:
            cad_fc = gis.get_cadastral_at_location(st.session_state.selected_lat, st.session_state.selected_lon)
        elif village_name:
            cad_fc = gis.get_cadastral_geojson(village_name)

        if cad_fc and cad_fc.get("features"):
            # Keep rendering fast on Streamlit if village has thousands of parcels by filtering to map center window if huge
            feats = cad_fc["features"]
            folium.GeoJson(
                {"type": "FeatureCollection", "features": feats},
                name="Surrounding Survey Boundaries",
                style_function=lambda _: {
                    "color": "#facc15",
                    "weight": 1.5,
                    "fillColor": "#fde047",
                    "fillOpacity": 0.04,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=["survey_no", "hissa", "village", "area_acres"],
                    aliases=["Survey No:", "Hissa:", "Village:", "Area (Acres):"],
                    sticky=True,
                ),
            ).add_to(fmap)

    # 4. Highlighted Selected Survey Parcel (Always stays highlighted even when surrounding toggle is OFF)
    if plot_data and plot_data.get("found") and plot_data.get("geometry_geojson"):
        folium.GeoJson(
            plot_data["geometry_geojson"],
            name="Selected Survey Parcel",
            style_function=lambda _: {
                "color": "#f97316",
                "weight": 3.5,
                "fillColor": "#fb923c",
                "fillOpacity": 0.08,
            },
        ).add_to(fmap)

    if st.session_state.selected_lat is not None and st.session_state.selected_lon is not None:
        sv = (plot_data or {}).get("survey_number", "Selected Site")
        folium.Marker(
            location=[st.session_state.selected_lat, st.session_state.selected_lon],
            tooltip=f"Selected: Sy. No. {sv}",
            icon=folium.Icon(color="blue", icon="map-pin", prefix="fa"),
        ).add_to(fmap)

    # 5. Polygon Drawing Tool for area consistency & valuation
    Draw(
        export=False,
        draw_options={
            "polyline": False,
            "circle": False,
            "rectangle": True,
            "polygon": True,
            "circlemarker": False,
            "marker": False,
        },
        edit_options={"edit": False, "remove": True},
    ).add_to(fmap)

    return fmap


def render_inspector_and_owner_panel(gis, pdf_svc, plot_data):
    st.subheader("Feature & Site Inspector")

    if not plot_data:
        st.info("Click any land parcel on the map, or select a sample parcel / village from the sidebar.")
        return

    if not plot_data.get("found"):
        st.warning(plot_data.get("error") or "No land parcel found at these coordinates inside the Bagalkot study area.")
        return

    # Boundary disambiguation selector if near boundary / overlapping parcels
    candidates = plot_data.get("boundary_candidates") or []
    if len(candidates) > 1:
        st.warning("Point lies near parcel boundary / multiple survey polygons. Select exact candidate:")
        cand_cols = st.columns(min(len(candidates), 4))
        for i, cand in enumerate(candidates[:4]):
            label = f"Sy. {cand.get('survey_number')}"
            if cand.get("hissa") and cand.get("hissa") != "*":
                label += f"/{cand.get('hissa')}"
            if cand_cols[i].button(label, key=f"cand_{cand.get('parcel_id')}"):
                select_plot_at(
                    gis,
                    st.session_state.selected_lat,
                    st.session_state.selected_lon,
                    preferred_parcel_id=cand.get("parcel_id"),
                )
                st.rerun()

    if not plot_data.get("cadastral_available") and plot_data.get("cadastral_missing_message"):
        st.info(plot_data["cadastral_missing_message"])

    bhoomi = plot_data.get("bhoomi_details") or {}
    la = plot_data.get("land_area") or {}
    lt = plot_data.get("land_type") or {}
    blc = plot_data.get("bagalkot_land_cost") or {}
    mkt = plot_data.get("market_valuation") or {}
    gw = plot_data.get("groundwater_intelligence") or {}
    road = plot_data.get("road_accessibility") or {}
    uz = plot_data.get("urban_development_zone") or {}
    us = plot_data.get("urban_suitability") or {}
    qcoords = plot_data.get("query_coordinates") or {}
    utm = qcoords.get("utm_zone_43n") or {}

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Survey No / Hissa", f"{plot_data.get('survey_number', 'N/A')} ({plot_data.get('hissa', '*')})")
    m2.metric("Parcel Area", f"{la.get('acres', 0)} Acres", la.get("guntas_formatted", ""))
    m3.metric("Land Cost (Preliminary Model)", blc.get("total_estimated_land_cost_formatted") or "Valuation Data Not Available")
    m4.metric("Groundwater Prospect", gw.get("prospect_category") or "Data Not Available")

    # Authorized Property Owner List & Cadastral Record Card
    owners = plot_data.get("owners") or bhoomi.get("owners") or []
    is_verified = bool(bhoomi.get("is_verified"))
    with st.container(border=True):
        st.markdown("**Authorized Property Owner List & Cadastral Record**")
        st.caption(
            f"Parcel ID: `{plot_data.get('plot_id')}` | Survey No: **{plot_data.get('survey_number')}** | "
            f"Hissa: **{plot_data.get('hissa', '*')}** (Surnoc: `{plot_data.get('surnoc', '*')}`) | "
            f"Village: **{plot_data.get('village_name')}**, Taluk: **{plot_data.get('taluk')}**, District: **{plot_data.get('district')}**"
        )
        if is_verified and owners:
            st.success(f"Officially Verified RTC Record ({bhoomi.get('rtc_reference', 'Authenticated')}) | Recorded Extent: {plot_data.get('recorded_extent', 'N/A')}")
            for idx, o in enumerate(owners, start=1):
                st.write(f"**{idx}. {o.get('name')}** ({o.get('relation', 'Recorded Holder')}) — _{o.get('share', 'Undivided Share')}_ `{o.get('khata_number', '')}`")
        else:
            st.warning("**Owner Information Not Available** — Official RTC owner lookup requires CAPTCHA verification on `landrecords.karnataka.gov.in`. No neighbour or village defaults are substituted.")

    # Structured 15-row Site Inspector Table
    rows = [
        ("1", "Plot ID / Parcel ID", str(plot_data.get("plot_id", "N/A"))),
        ("2", "Survey Number / Hissa / Surnoc", f"Sy. No. {plot_data.get('survey_number')} | Hissa: {plot_data.get('hissa', '*')} | Surnoc: {plot_data.get('surnoc', '*')} | Extent: {plot_data.get('recorded_extent', 'N/A')}"),
        ("3", "Owner Name", str(plot_data.get("owner_name", "Owner Information Not Available"))),
        ("4", "Ownership / RTC / Bhoomi Record", f"{bhoomi.get('rtc_status', 'Not Verified')} | Ref: {bhoomi.get('rtc_reference', 'Not Linked')}"),
        ("5", "Village / Hobli / Taluk / District", f"{plot_data.get('village_name')} | Hobli: {plot_data.get('hobli', 'Kasaba')} | Taluk: {plot_data.get('taluk')} | District: {plot_data.get('district')}"),
        ("6", "Coordinates (WGS 84 & UTM 43N)", f"{qcoords.get('latitude')}, {qcoords.get('longitude')} | UTM 43N: {utm.get('easting')} E, {utm.get('northing')} N"),
        ("7", "Plot Area (Consistent EPSG:32643)", f"{la.get('acres', 0)} Acres | {la.get('guntas_formatted', '')} | {la.get('hectares', 0)} Ha | {la.get('sq_meters', 0):,.2f} m²"),
        ("8", "Land Classification & LULC", f"{lt.get('classification', 'N/A')} ({lt.get('category', '')}) — {lt.get('statutory_status', '')}"),
        ("9", "Preliminary Bagalkot Land-Price Model", f"Rate: {blc.get('rate_per_acre_formatted', 'N/A')} (Baseline × {blc.get('highway_multiplier', 'N/A')}) | Total: {blc.get('total_estimated_land_cost_formatted', 'Valuation Data Not Available')}"),
        ("10", "Rate per Gunta / Rate per m²", f"{blc.get('rate_per_gunta_formatted', 'N/A')} | {blc.get('rate_per_sqm_formatted', 'N/A')}"),
        ("11", "Present Market Valuation (Uncertified)", f"{mkt.get('total_estimated_market_value_formatted', 'Market Rate Data Not Available')} — Source: {mkt.get('valuation_source', 'N/A')}"),
        ("12", "Highway Proximity", f"{road.get('highway_formatted_distance', road.get('formatted_distance', 'N/A'))} ({road.get('highway_name', 'Road Network')})"),
        ("13", "Urban Zone & AHP Suitability", f"{uz.get('zone', 'Outside Defined Zones')} | {us.get('classification', 'N/A')} ({us.get('rank', '')})"),
        ("14", "Groundwater Prospects (ISRO Bhuvan GWIS)", f"{gw.get('prospect_category', 'Data Not Available')} | Yield: {gw.get('estimated_yield', 'N/A')} | Depth: {gw.get('depth_to_groundwater_table', 'Data Not Available')}"),
        ("15", "Data Sources & CRS", "EPSG:32643 (UTM 43N) | Karnataka BhoomiMaps / SSLR & KSRSAC"),
    ]
    st.table({"No.": [r[0] for r in rows], "Parameter": [r[1] for r in rows], "Value": [r[2] for r in rows]})

    # PDF Export Button
    try:
        pdf_bytes = pdf_svc.generate_pdf_report(plot_data)
        st.download_button(
            label="📄 Download Official A4 PDF Site Report",
            data=pdf_bytes,
            file_name=f"Bagalkot_GIS_Report_{str(plot_data.get('plot_id', 'parcel')).replace('/', '_')}.pdf",
            mime="application/pdf",
            type="primary",
        )
    except Exception as e:
        st.error(f"PDF export error: {e}")


def render_drawn_polygon_analysis(drawn):
    if not drawn:
        return
    if not drawn.get("found") and drawn.get("error"):
        st.warning(drawn["error"])
        return

    with st.expander("📐 Drawn Polygon UTM 43N Measurement & Area Comparison", expanded=True):
        m_area = drawn.get("measured_area") or drawn.get("land_area") or {}
        comp = drawn.get("area_comparison") or {}
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Drawn Area (Acres)", f"{m_area.get('acres', 0)}")
        c2.metric("Drawn Area (Guntas)", f"{m_area.get('guntas_formatted', 'N/A')}")
        c3.metric("Drawn Area (m²)", f"{m_area.get('sq_meters', 0):,.2f} m²")
        c4.metric("Drawn Area (Ha)", f"{m_area.get('hectares', 0)}")
        if comp.get("has_underlying_parcel"):
            st.write(
                f"**Underlying Parcel Comparison ({comp.get('underlying_parcel_id', '')}):** "
                f"Authoritative Area: `{comp.get('actual_parcel_acres', 'N/A')} Ac` | "
                f"Difference: `{comp.get('difference_sqm', 'N/A')} m²` (`{comp.get('difference_percentage', 'N/A')}%`)"
            )


def main():
    init_session_state()
    if not check_authentication():
        return

    gis, pdf_svc = load_services()

    st.title("Bagalkot GIS Urban Suitability & Land Availability Portal")
    st.caption(
        "Basaveshwar Engineering College, Bagalkote – Civil Engineering Department | "
        "Karnataka BhoomiMaps Cadastral Surveys & Multi-Criteria Urban Planning (EPSG:32643)"
    )

    with st.sidebar:
        st.header("GIS Controls")
        basemap_mode = st.radio(
            "Basemap",
            [
                "Street Map (OpenStreetMap)",
                "Street Map (Esri World Street)",
                "CARTO Voyager (Street)",
                "Satellite Imagery",
            ],
            index=0,
        )

        villages_raw = gis.list_villages()
        village_names = sorted({v["name"] for v in villages_raw if v.get("name")})
        v_options = ["-- Entire Bagalkot Study Area --"] + village_names
        curr_idx = 0
        if st.session_state.selected_village in village_names:
            curr_idx = village_names.index(st.session_state.selected_village) + 1

        chosen_village = st.selectbox("Search / Select Revenue Village (217 Villages)", v_options, index=curr_idx)
        if chosen_village == "-- Entire Bagalkot Study Area --":
            if st.session_state.selected_village is not None:
                st.session_state.selected_village = None
                st.session_state.show_surrounding_boundaries = False
        elif chosen_village != st.session_state.selected_village:
            st.session_state.selected_village = chosen_village
            st.session_state.show_surrounding_boundaries = False
            try:
                va = gis.get_village_analysis(chosen_village)
                if va and va.get("centroid"):
                    st.session_state.map_center = va["centroid"]
                    st.session_state.map_zoom = 14
            except Exception:
                pass

        has_context = bool(st.session_state.selected_village or (st.session_state.selected_plot and st.session_state.selected_plot.get("found")))
        if has_context:
            st.session_state.show_surrounding_boundaries = st.toggle(
                "Survey Boundaries (Surrounding Parcels)",
                value=st.session_state.show_surrounding_boundaries,
                help="Show or hide surrounding Karnataka BhoomiMaps cadastral polygons. Selected parcel stays highlighted when OFF.",
            )
        else:
            st.caption("Select a village or click a parcel to enable the Survey Boundaries toggle.")

        show_zones = st.checkbox("Show Urban Suitability Zones (Zone 1–4)", value=False, disabled=not bool(st.session_state.selected_village))

        st.divider()
        st.markdown("**Quick Verified Parcel Presets**")
        if st.button("Bagalakota Sy. No. 102 (Joint Khatedars)", use_container_width=True):
            select_plot_at(gis, 16.162071, 75.688898)
            st.rerun()
        if st.button("Muchakhandi Sy. No. 31 (Unlinked Owner)", use_container_width=True):
            select_plot_at(gis, 16.147569, 75.656947)
            st.rerun()
        if st.button("Muchakhandi Sy. No. 88 (Verified RTC)", use_container_width=True):
            select_plot_at(gis, 16.167136, 75.656906)
            st.rerun()

        if st.button("Clear Selection", use_container_width=True):
            st.session_state.selected_plot = None
            st.session_state.selected_lat = None
            st.session_state.selected_lon = None
            st.session_state.drawn_analysis = None
            st.session_state.show_surrounding_boundaries = False
            st.rerun()

    col_map, col_info = st.columns([1.25, 1.0])
    with col_map:
        fmap = build_map(gis, basemap_mode, show_zones)
        map_out = st_folium(
            fmap,
            height=620,
            width=None,
            returned_objects=["last_clicked", "all_drawings"],
            key="bagalkot_main_map",
        )

        if map_out:
            clicked = map_out.get("last_clicked")
            if clicked and clicked.get("lat") is not None and clicked.get("lng") is not None:
                clat, clng = round(float(clicked["lat"]), 6), round(float(clicked["lng"]), 6)
                prev_lat = round(float(st.session_state.selected_lat), 6) if st.session_state.selected_lat is not None else None
                prev_lon = round(float(st.session_state.selected_lon), 6) if st.session_state.selected_lon is not None else None
                if (clat, clng) != (prev_lat, prev_lon):
                    select_plot_at(gis, clat, clng)
                    st.rerun()

            drawings = map_out.get("all_drawings") or []
            if drawings:
                last_geom = drawings[-1].get("geometry") or {}
                if last_geom.get("type") == "Polygon" and last_geom.get("coordinates"):
                    ring = last_geom["coordinates"][0]
                    coords_wgs = [[pt[1], pt[0]] for pt in ring]
                    st.session_state.drawn_analysis = gis.analyze_drawn_polygon(coords_wgs)

    with col_info:
        render_drawn_polygon_analysis(st.session_state.drawn_analysis)
        render_inspector_and_owner_panel(gis, pdf_svc, st.session_state.selected_plot)


if __name__ == "__main__":
    main()
