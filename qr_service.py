"""
Exhibition QR Code & Public Portal URL Service for Bagalkot GIS Portal.
- Validates public deployed website URLs and strictly rejects localhost, 127.0.0.1,
  private LAN IPs, and temporary development tunnel domains.
- Generates high-resolution PNG and scalable vector SVG exhibition QR posters
  with dark navy-blue modules on crisp white background, a centered GIS pin emblem
  protected by Level H (30%) QR error correction, and college exhibition branding.
"""

import os
import io
import re
import json
import html
import ipaddress
import urllib.parse
from datetime import datetime
from reportlab.graphics.barcode import qr as qr_mod
from PIL import Image, ImageDraw, ImageFont

import config


TEMPORARY_TUNNEL_SUFFIXES = (
    ".trycloudflare.com",
    ".lhr.life",
    ".localhost.run",
    ".serveousercontent.com",
    ".serveo.net",
    ".loca.lt",
    ".ngrok-free.app",
    ".ngrok.io",
    ".pinggy.link",
    ".pinggy.io",
)

LOCAL_HOSTNAMES = {"localhost", "127.0.0.1", "0.0.0.0", "::1", "[::1]"}


class PortalQRService:
    """Manages deployed public URL resolution and scannable exhibition QR generation."""

    NAVY_QR = "#0F2454"
    NAVY_DARK = "#0B193D"
    ACCENT_EMERALD = "#047857"
    ACCENT_GOLD = "#D97706"
    SLATE_TEXT = "#334155"
    MUTED_TEXT = "#475569"

    HEADING = "SCAN TO EXPLORE OUR GIS WEBSITE"
    SUBTITLE = "Bagalkot GIS Urban Suitability & Land Availability Portal"
    COLLEGE_INFO = "Basaveshwar Engineering College, Bagalkote \u2013 Civil Engineering Department"
    CAPTION = "Explore Interactive GIS Mapping, Land Suitability & Site Analysis."

    def __init__(self, data_dir=None):
        self.data_dir = data_dir or config.DATA_DIR
        os.makedirs(self.data_dir, exist_ok=True)
        self.config_file = os.path.join(self.data_dir, "portal_config.json")

    def _load_saved_config(self):
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_config(self, cfg):
        with open(self.config_file, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)

    @classmethod
    def validate_public_url(cls, raw_url):
        """
        Validates that a URL is a permanent public HTTP/HTTPS website URL.
        Rejects localhost, 127.0.0.1, private LAN IPs, and temporary tunnel URLs.
        Returns (is_valid: bool, normalized_url_or_None: str, reason: str).
        """
        if not raw_url or not isinstance(raw_url, str):
            return False, None, "No public URL provided."

        candidate = raw_url.strip()
        if not candidate:
            return False, None, "Empty URL provided."

        if "://" not in candidate:
            candidate = "https://" + candidate

        try:
            parsed = urllib.parse.urlparse(candidate)
        except Exception:
            return False, None, "Malformed URL format."

        scheme = (parsed.scheme or "").lower()
        if scheme not in ("http", "https"):
            return False, None, "URL must use https:// or http://."

        host = (parsed.hostname or "").lower().strip()
        if not host:
            return False, None, "URL does not include a valid domain host."

        if host in LOCAL_HOSTNAMES or host.endswith(".local"):
            return False, None, f"Local development host '{host}' is not allowed for exhibition QR codes."

        try:
            ip_obj = ipaddress.ip_address(host)
            if (
                ip_obj.is_loopback
                or ip_obj.is_private
                or ip_obj.is_link_local
                or ip_obj.is_unspecified
                or ip_obj.is_reserved
            ):
                return False, None, f"Local or private IP address '{host}' cannot be used as a public QR URL."
        except ValueError:
            # Domain name check
            if "." not in host:
                return False, None, f"Single-label hostname '{host}' is not a public internet domain."

        for suffix in TEMPORARY_TUNNEL_SUFFIXES:
            if host == suffix.lstrip(".") or host.endswith(suffix):
                return (
                    False,
                    None,
                    f"Temporary development tunnel domain '{host}' is not permanent. Deploy to a permanent public host first.",
                )

        # Normalize trailing slash cleanly
        clean_path = parsed.path.rstrip("/")
        normalized = f"{scheme}://{parsed.netloc}{clean_path}"
        if not clean_path:
            normalized = f"{scheme}://{parsed.netloc}/"

        return True, normalized, "Valid permanent public website URL."

    def resolve_public_url(self, request_url_root=None):
        """
        Resolves the authoritative permanent deployed public URL from:
        1. config.PUBLIC_SITE_URL / PUBLIC_SITE_URL env var
        2. data/portal_config.json ('public_site_url')
        3. Current request host URL (ONLY if it is a permanent public domain, not local or temporary tunnel)
        Returns a status dictionary.
        """
        env_url = os.environ.get("PUBLIC_SITE_URL") or getattr(config, "PUBLIC_SITE_URL", "")
        if env_url:
            ok, norm, reason = self.validate_public_url(env_url)
            if ok:
                return {
                    "deployed": True,
                    "public_url": norm,
                    "source": "environment_config",
                    "status": "ready",
                    "message": "Using deployed public website URL from server environment configuration.",
                    "current_request_url": request_url_root,
                }

        saved = self._load_saved_config()
        saved_url = saved.get("public_site_url", "")
        if saved_url:
            ok, norm, reason = self.validate_public_url(saved_url)
            if ok:
                return {
                    "deployed": True,
                    "public_url": norm,
                    "source": "portal_config",
                    "status": "ready",
                    "message": "Using configured deployed public website URL.",
                    "current_request_url": request_url_root,
                }

        if request_url_root:
            ok, norm, reason = self.validate_public_url(request_url_root)
            if ok:
                return {
                    "deployed": True,
                    "public_url": norm,
                    "source": "live_deployed_host",
                    "status": "ready",
                    "message": "Detected permanent deployed public domain from live request host.",
                    "current_request_url": request_url_root,
                }
            rejection_reason = reason
        else:
            rejection_reason = "No deployed public website URL is configured in project settings."

        return {
            "deployed": False,
            "public_url": None,
            "source": None,
            "status": "deployment_required",
            "message": (
                "Deployment required before generating the final exhibition QR code. "
                f"{rejection_reason} "
                "Deploy this project (using render.yaml, Dockerfile, or pythonanywhere_wsgi.py) "
                "or set PUBLIC_SITE_URL to your permanent public HTTPS domain."
            ),
            "current_request_url": request_url_root,
        }

    def set_public_url(self, raw_url):
        """Validates and persists a permanent public website URL into data/portal_config.json."""
        ok, norm, reason = self.validate_public_url(raw_url)
        if not ok:
            return {"success": False, "error": reason}

        cfg = self._load_saved_config()
        cfg["public_site_url"] = norm
        cfg["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._save_config(cfg)
        return {"success": True, "public_url": norm, "message": "Deployed public website URL saved successfully."}

    def clear_public_url(self):
        """Clears the persisted public website URL."""
        cfg = self._load_saved_config()
        cfg.pop("public_site_url", None)
        cfg["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._save_config(cfg)
        return {"success": True, "message": "Configured public website URL cleared."}

    def _build_qr_matrix(self, target_url):
        """
        Builds a QR matrix using Error Correction Level H (30% recovery) so the small
        central GIS location badge preserves full scannability across mobile cameras.
        """
        widget = qr_mod.QrCodeWidget(target_url, barLevel="H")
        if not getattr(widget.qr, "modules", None):
            widget.qr.make()
        if len(widget.qr.dataList) != 1 or widget.qr.dataList[0].data != target_url.encode("utf-8"):
            raise ValueError("QR code payload verification mismatch.")
        return widget.qr.modules, widget.qr.version

    def generate_poster_svg(self, target_url):
        """
        Generates a scalable vector SVG exhibition QR poster for posters & printing.
        """
        ok, norm_url, reason = self.validate_public_url(target_url)
        if not ok:
            raise ValueError(reason)

        matrix, version = self._build_qr_matrix(norm_url)
        n = len(matrix)

        # Poster layout in crisp vector coordinates (900 x 1160 viewBox)
        vb_w = 900
        vb_h = 1160
        qr_box_size = 560
        quiet_modules = 4
        total_modules = n + 2 * quiet_modules
        mod_size = qr_box_size / total_modules
        qr_x0 = (vb_w - qr_box_size) / 2.0
        qr_y0 = 265.0

        # Central badge covers ~14% width (well within Level H 30% tolerance, preserving all finder/timing patterns)
        badge_r = qr_box_size * 0.088
        cx = vb_w / 2.0
        cy = qr_y0 + qr_box_size / 2.0

        # Build crisp QR module <rect> elements skipping only the central clear disc
        rects = []
        for r_idx, row in enumerate(matrix):
            for c_idx, val in enumerate(row):
                if not val:
                    continue
                mx = qr_x0 + (c_idx + quiet_modules) * mod_size
                my = qr_y0 + (r_idx + quiet_modules) * mod_size
                mcx = mx + mod_size * 0.5
                mcy = my + mod_size * 0.5
                # Keep central badge zone clear for the GIS logo
                if ((mcx - cx) ** 2 + (mcy - cy) ** 2) <= (badge_r + mod_size * 0.6) ** 2:
                    continue
                rects.append(
                    f'<rect x="{mx:.2f}" y="{my:.2f}" width="{mod_size + 0.15:.2f}" '
                    f'height="{mod_size + 0.15:.2f}" fill="{self.NAVY_QR}"/>'
                )

        esc_url = html.escape(norm_url)
        esc_head = html.escape(self.HEADING)
        esc_sub = html.escape(self.SUBTITLE)
        esc_col = html.escape(self.COLLEGE_INFO)
        esc_cap = html.escape(self.CAPTION)

        svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb_w} {vb_h}" width="{vb_w}" height="{vb_h}" role="img" aria-label="{esc_head}">
  <defs>
    <linearGradient id="headerGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0B193D"/>
      <stop offset="100%" stop-color="#1E3A8A"/>
    </linearGradient>
    <filter id="cardShadow" x="-10%" y="-10%" width="120%" height="120%">
      <feDropShadow dx="0" dy="8" stdDeviation="14" flood-color="#0F172A" flood-opacity="0.10"/>
    </filter>
  </defs>

  <!-- Crisp White Outer Poster Background -->
  <rect x="0" y="0" width="{vb_w}" height="{vb_h}" fill="#FFFFFF"/>
  <rect x="20" y="20" width="{vb_w - 40}" height="{vb_h - 40}" rx="28" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="2.5"/>

  <!-- Top Header Banner -->
  <rect x="20" y="20" width="{vb_w - 40}" height="175" rx="28" fill="url(#headerGrad)"/>
  <rect x="20" y="155" width="{vb_w - 40}" height="40" fill="url(#headerGrad)"/>
  <rect x="20" y="191" width="{vb_w - 40}" height="4" fill="#10B981"/>

  <text x="{vb_w/2}" y="82" text-anchor="middle" font-family="Inter, Arial, Helvetica, sans-serif" font-size="31" font-weight="800" fill="#FFFFFF" letter-spacing="1.2">{esc_head}</text>
  <text x="{vb_w/2}" y="126" text-anchor="middle" font-family="Inter, Arial, Helvetica, sans-serif" font-size="21" font-weight="600" fill="#A7F3D0">{esc_sub}</text>
  <text x="{vb_w/2}" y="164" text-anchor="middle" font-family="Inter, Arial, Helvetica, sans-serif" font-size="16" font-weight="500" fill="#E2E8F0">{esc_col}</text>

  <!-- Dedicated White Quiet-Zone QR Card -->
  <rect x="{qr_x0 - 24:.1f}" y="{qr_y0 - 24:.1f}" width="{qr_box_size + 48:.1f}" height="{qr_box_size + 48:.1f}" rx="22" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="2" filter="url(#cardShadow)"/>
  <rect x="{qr_x0:.1f}" y="{qr_y0:.1f}" width="{qr_box_size:.1f}" height="{qr_box_size:.1f}" fill="#FFFFFF"/>

  <!-- Dark Navy-Blue QR Pattern -->
  <g id="qr-modules">
    {''.join(rects)}
  </g>

  <!-- Central GIS / Location Pin Emblem (Protected by Level H 30% ECC) -->
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{badge_r:.1f}" fill="#FFFFFF" stroke="#0F2454" stroke-width="3.5"/>
  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{badge_r - 7:.1f}" fill="#EFF6FF"/>
  <!-- Map Pin + Globe Lines -->
  <path d="M {cx:.1f} {cy - 22:.1f} C {cx - 12:.1f} {cy - 22:.1f}, {cx - 21:.1f} {cy - 13:.1f}, {cx - 21:.1f} {cy - 1:.1f} C {cx - 21:.1f} {cy + 13:.1f}, {cx:.1f} {cy + 27:.1f}, {cx:.1f} {cy + 27:.1f} C {cx:.1f} {cy + 27:.1f}, {cx + 21:.1f} {cy + 13:.1f}, {cx + 21:.1f} {cy - 1:.1f} C {cx + 21:.1f} {cy - 13:.1f}, {cx + 12:.1f} {cy - 22:.1f}, {cx:.1f} {cy - 22:.1f} Z" fill="{self.NAVY_QR}"/>
  <circle cx="{cx:.1f}" cy="{cy - 2:.1f}" r="8.5" fill="#10B981" stroke="#FFFFFF" stroke-width="2.5"/>

  <!-- Bottom Exhibition Caption & Verified URL -->
  <text x="{vb_w/2}" y="918" text-anchor="middle" font-family="Inter, Arial, Helvetica, sans-serif" font-size="22" font-weight="700" fill="#0F2454">{esc_cap}</text>

  <rect x="90" y="952" width="{vb_w - 180}" height="56" rx="14" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
  <text x="{vb_w/2}" y="987" text-anchor="middle" font-family="Consolas, 'Courier New', monospace" font-size="18" font-weight="700" fill="#1E3A8A">{esc_url}</text>

  <text x="{vb_w/2}" y="1054" text-anchor="middle" font-family="Inter, Arial, Helvetica, sans-serif" font-size="15.5" font-weight="600" fill="#047857">Open your mobile camera or Google Lens and point at the QR code above</text>
  <text x="{vb_w/2}" y="1090" text-anchor="middle" font-family="Inter, Arial, Helvetica, sans-serif" font-size="14" font-weight="500" fill="#64748B">QR Version {version} &#8226; Error Correction Level H (30%) &#8226; Bagalkot District GIS Framework</text>
</svg>
"""
        return svg

    def _load_font(self, names, size):
        for name in names:
            try:
                return ImageFont.truetype(name, size)
            except Exception:
                continue
        return ImageFont.load_default()

    def _draw_centered_text(self, draw, text, center_x, y, font, fill, max_width=None):
        """Draws centered text, automatically wrapping or scaling down if wider than max_width."""
        if max_width:
            bbox = draw.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            if tw > max_width:
                # Try wrapping on spaces into max 2 lines
                words = text.split()
                line1, line2 = [], []
                for w in words:
                    test_l1 = " ".join(line1 + [w])
                    b1 = draw.textbbox((0, 0), test_l1, font=font)
                    if (b1[2] - b1[0]) <= max_width and not line2:
                        line1.append(w)
                    else:
                        line2.append(w)
                if line1 and line2:
                    l1 = " ".join(line1)
                    l2 = " ".join(line2)
                    b1 = draw.textbbox((0, 0), l1, font=font)
                    b2 = draw.textbbox((0, 0), l2, font=font)
                    draw.text((center_x - (b1[2] - b1[0]) / 2, y), l1, font=font, fill=fill)
                    draw.text((center_x - (b2[2] - b2[0]) / 2, y + (b1[3] - b1[1]) + 8), l2, font=font, fill=fill)
                    return

        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((center_x - tw / 2, y), text, font=font, fill=fill)

    def generate_poster_png(self, target_url):
        """
        Generates a high-resolution (1200 x 1540) PNG exhibition QR poster with:
        - White background + dark navy-blue QR pattern
        - Small GIS location-pin logo in the centre (protected by Level H ECC)
        - Heading, Subtitle, College ID, Caption, and crisp quiet zones
        """
        ok, norm_url, reason = self.validate_public_url(target_url)
        if not ok:
            raise ValueError(reason)

        matrix, version = self._build_qr_matrix(norm_url)
        n = len(matrix)

        img_w, img_h = 1200, 1540
        img = Image.new("RGB", (img_w, img_h), "#FFFFFF")
        draw = ImageDraw.Draw(img)

        # Subtle outer card border & header banner
        draw.rounded_rectangle([28, 28, img_w - 28, img_h - 28], radius=34, fill="#FFFFFF", outline="#CBD5E1", width=3)
        draw.rounded_rectangle([28, 28, img_w - 28, 250], radius=34, fill=self.NAVY_DARK)
        draw.rectangle([28, 200, img_w - 28, 250], fill=self.NAVY_DARK)
        draw.rectangle([28, 244, img_w - 28, 252], fill="#10B981")

        f_head = self._load_font(["arialbd.ttf", "DejaVuSans-Bold.ttf"], 38)
        f_sub = self._load_font(["arialbd.ttf", "DejaVuSans-Bold.ttf"], 25)
        f_col = self._load_font(["arial.ttf", "DejaVuSans.ttf"], 20)
        f_cap = self._load_font(["arialbd.ttf", "DejaVuSans-Bold.ttf"], 26)
        f_url = self._load_font(["consolab.ttf", "consola.ttf", "DejaVuSansMono.ttf"], 22)
        f_foot = self._load_font(["arial.ttf", "DejaVuSans.ttf"], 19)

        self._draw_centered_text(draw, self.HEADING, img_w / 2, 68, f_head, "#FFFFFF", img_w - 110)
        self._draw_centered_text(draw, self.SUBTITLE, img_w / 2, 132, f_sub, "#A7F3D0", img_w - 110)
        self._draw_centered_text(draw, self.COLLEGE_INFO, img_w / 2, 186, f_col, "#E2E8F0", img_w - 110)

        # Pure white QR container with generous quiet zone
        qr_box = 760
        quiet_modules = 4
        total_mods = n + 2 * quiet_modules
        mod_px = qr_box / total_mods
        qr_x0 = (img_w - qr_box) / 2.0
        qr_y0 = 335.0

        draw.rounded_rectangle(
            [qr_x0 - 30, qr_y0 - 30, qr_x0 + qr_box + 30, qr_y0 + qr_box + 30],
            radius=28,
            fill="#FFFFFF",
            outline="#E2E8F0",
            width=3,
        )

        cx = img_w / 2.0
        cy = qr_y0 + qr_box / 2.0
        badge_r = qr_box * 0.088

        for r_idx, row in enumerate(matrix):
            for c_idx, val in enumerate(row):
                if not val:
                    continue
                mx0 = qr_x0 + (c_idx + quiet_modules) * mod_px
                my0 = qr_y0 + (r_idx + quiet_modules) * mod_px
                mx1 = mx0 + mod_px
                my1 = my0 + mod_px
                mcx = (mx0 + mx1) * 0.5
                mcy = (my0 + my1) * 0.5
                if ((mcx - cx) ** 2 + (mcy - cy) ** 2) <= (badge_r + mod_px * 0.6) ** 2:
                    continue
                draw.rectangle([round(mx0), round(my0), round(mx1), round(my1)], fill=self.NAVY_QR)

        # Central GIS location-pin badge
        draw.ellipse([cx - badge_r, cy - badge_r, cx + badge_r, cy + badge_r], fill="#FFFFFF", outline=self.NAVY_QR, width=5)
        inner_r = badge_r - 9
        draw.ellipse([cx - inner_r, cy - inner_r, cx + inner_r, cy + inner_r], fill="#EFF6FF")

        # Draw crisp GIS map pin in the center
        pin_r = 25
        pin_top_y = cy - 6
        draw.ellipse([cx - pin_r, pin_top_y - pin_r, cx + pin_r, pin_top_y + pin_r], fill=self.NAVY_QR)
        draw.polygon(
            [(cx - pin_r + 3, pin_top_y + 8), (cx + pin_r - 3, pin_top_y + 8), (cx, cy + 36)],
            fill=self.NAVY_QR,
        )
        dot_r = 10
        draw.ellipse([cx - dot_r, pin_top_y - dot_r, cx + dot_r, pin_top_y + dot_r], fill="#10B981", outline="#FFFFFF", width=3)

        # Bottom exhibition caption and URL pill
        self._draw_centered_text(draw, self.CAPTION, img_w / 2, 1175, f_cap, self.NAVY_QR, img_w - 140)
        draw.rounded_rectangle([100, 1255, img_w - 100, 1335], radius=16, fill="#F8FAFC", outline="#CBD5E1", width=2)
        self._draw_centered_text(draw, norm_url, img_w / 2, 1282, f_url, "#1E3A8A", img_w - 240)

        self._draw_centered_text(
            draw,
            "Point your mobile camera or Google Lens at the QR code above to launch the portal",
            img_w / 2,
            1385,
            f_foot,
            self.ACCENT_EMERALD,
            img_w - 140,
        )
        self._draw_centered_text(
            draw,
            f"QR Version {version}  •  Error Correction Level H (30%)  •  Bagalkot District GIS Framework",
            img_w / 2,
            1432,
            f_foot,
            "#64748B",
            img_w - 140,
        )

        buf = io.BytesIO()
        img.save(buf, format="PNG", dpi=(300, 300))
        buf.seek(0)
        return buf.getvalue()
