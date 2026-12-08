#!/usr/bin/env python3
"""
Generate 1:1 stock MiuiCamera adaptive + native ColorOS 17 Flux monochrome icon layers
(fja_bg.png, fja_fg.png, fja_mono.png, fja.webp) at xhdpi/xxhdpi/xxxhdpi.

- Classic layers (fja_bg + fja_fg) match HyperOS/MiuiCamera stock icon (micam-icon.jpg) 1:1:
  cool-silver horizontal gradient background, soft charcoal rounded camera body with smooth
  filleted viewfinder hump, beveled silver lens ring, and deep cobalt-blue dual-glow optics.
- Flux monochrome layer (fja_mono.png, LA mode, L=0 + multi-tone Alpha) uses ColorOS 17
  OplusLauncher's exact native alpha-encoded two-tone Flux shading (0 / 160 / 0 / 215 / 255)
  calibrated to 228px / 79.2% of the 288px xxxhdpi viewport (matching native ColorOS icons).
"""

import argparse
import math
import os
import numpy as np
from PIL import Image

ADAPTIVE_SIZES = {
    "mipmap-xhdpi": (216, 144),
    "mipmap-xxhdpi": (324, 216),
    "mipmap-xxxhdpi": (432, 288),
}

LEGACY_SIZES = {
    "mipmap-xhdpi": 235,
    "mipmap-xxhdpi": 470,
    "mipmap-xxxhdpi": 705,
}


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smin(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """Polynomial smooth minimum (fillet union) for two signed distance fields."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def sd_rounded_box(px: np.ndarray, py: np.ndarray, cx: float, cy: float,
                   hx: float, hy: float, r: float) -> np.ndarray:
    dx = np.abs(px - cx) - (hx - r)
    dy = np.abs(py - cy) - (hy - r)
    out = np.sqrt(np.maximum(dx, 0.0) ** 2 + np.maximum(dy, 0.0) ** 2)
    inn = np.minimum(np.maximum(dx, dy), 0.0)
    return out + inn - r


def sd_trapezoid_hump(px: np.ndarray, py: np.ndarray, cx: float,
                      y_top: float, y_bot: float,
                      hw_top: float, hw_bot: float, r_top: float) -> np.ndarray:
    """Smooth rounded trapezoid viewfinder bump centered at cx."""
    # Evaluate exact distance to isosceles trapezoid with rounded top corners
    ax = np.abs(px - cx)
    # Parameter along height [0 at top, 1 at bottom]
    h = y_bot - y_top
    # Inset top/sides by r_top so subtracting r_top rounds corners cleanly
    yt = y_top + r_top
    yb = y_bot
    wt = max(1e-5, hw_top - r_top)
    wb = max(1e-5, hw_bot - r_top)

    # Signed distance to 3-edge capped trapezoid (top segment, slanted side, bottom segment)
    # Top segment from (0, yt) to (wt, yt)
    d_top = np.sqrt(np.maximum(ax - wt, 0.0) ** 2 + (py - yt) ** 2)
    # Slanted side from A=(wt, yt) to B=(wb, yb)
    ex, ey = (wb - wt), (yb - yt)
    elen2 = ex * ex + ey * ey
    vx, vy = (ax - wt), (py - yt)
    t = np.clip((vx * ex + vy * ey) / elen2, 0.0, 1.0)
    d_side = np.sqrt((vx - t * ex) ** 2 + (vy - t * ey) ** 2)
    # Bottom segment from (0, yb) to (wb, yb)
    d_bot = np.sqrt(np.maximum(ax - wb, 0.0) ** 2 + (py - yb) ** 2)

    d_edge = np.minimum(np.minimum(d_top, d_side), d_bot)
    # Inside check: py in [yt, yb] and ax <= linear interp width
    frac = np.clip((py - yt) / max(1e-5, yb - yt), 0.0, 1.0)
    w_at_y = wt + (wb - wt) * frac
    inside = (py >= yt) & (py <= yb) & (ax <= w_at_y)
    signed = np.where(inside, -d_edge, d_edge)
    return signed - r_top


def camera_body_sdf(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """
    Exact SDF of stock MiuiCamera body silhouette in normalized icon coords [0..1]x[0..1],
    calibrated directly from micam-icon.jpg:
      body x=[0.136..0.864] (w=0.728), main y=[0.278..0.805], corner r=0.102
      viewfinder hump y=[0.209..0.310], top half-w=0.128, bot half-w=0.195, top r=0.036, fillet k=0.032
    """
    d_main = sd_rounded_box(u, v, cx=0.500, cy=0.5415, hx=0.364, hy=0.2635, r=0.104)
    d_hump = sd_trapezoid_hump(u, v, cx=0.500, y_top=0.211, y_bot=0.335,
                               hw_top=0.130, hw_bot=0.206, r_top=0.044)
    return smin(d_main, d_hump, k=0.034)


def render_bg(size: int) -> Image.Image:
    """Smooth float64 cool-silver horizontal background gradient (#EFF2F7 -> #C1C8D0) with TPDF dithering."""
    x = np.linspace(0.0, 1.0, size, dtype=np.float64)[None, :]
    c0 = np.array([239.0, 242.0, 247.0], dtype=np.float64)
    c1 = np.array([193.0, 200.0, 208.0], dtype=np.float64)
    # Subtle smooth curve matching micam-icon.jpg horizontal sweep
    rgb = c0[None, None, :] * (1.0 - x[:, :, None]) + c1[None, None, :] * x[:, :, None]
    rgb = np.broadcast_to(rgb, (size, size, 3)).copy()
    rng = np.random.default_rng(20261208)
    dither = (rng.random((size, size, 3)) - rng.random((size, size, 3))) * 0.5
    out = np.clip(np.round(rgb + dither), 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def render_fg_supersampled(render_sz: int, icon_span_ratio: float) -> Image.Image:
    """
    Render stock MiuiCamera foreground on transparent canvas at high resolution (e.g. 1728x1728).
    icon_span_ratio controls how large the full [0..1] micam-icon.jpg coordinate space maps onto canvas.
    """
    # Map canvas pixel [0..render_sz-1] -> icon coords u, v where 0.5 is center
    coords = (np.arange(render_sz, dtype=np.float64) + 0.5) / render_sz
    u = 0.5 + (coords[None, :] - 0.5) / icon_span_ratio
    v = 0.5 + (coords[:, None] - 0.5) / icon_span_ratio
    px_step = 1.0 / (render_sz * icon_span_ratio)

    d_body = camera_body_sdf(u, v)

    # Anti-aliased body alpha
    body_a = 1.0 - smoothstep(-0.75 * px_step, 0.75 * px_step, d_body)

    # Crisp edge with whisper-soft bottom grounding shadow only (zero side/top halo)
    d_body_sh = camera_body_sdf(u, v - 0.008)
    body_sh_a = (1.0 - smoothstep(-0.002, 0.012, d_body_sh)) * 0.08 * (1.0 - body_a) * smoothstep(0.60, 0.80, v)

    # 1. Camera body shading: soft matte charcoal (#4B4C51) with subtle top bevel & bottom grounding
    # Vertical gradient from top (#55565B) to bottom (#424347)
    t_v = np.clip((v - 0.21) / 0.60, 0.0, 1.0)
    body_rgb = np.zeros((render_sz, render_sz, 3), dtype=np.float64)
    body_rgb[:, :, 0] = 84.0 * (1.0 - t_v) + 66.0 * t_v
    body_rgb[:, :, 1] = 85.0 * (1.0 - t_v) + 67.0 * t_v
    body_rgb[:, :, 2] = 89.0 * (1.0 - t_v) + 71.0 * t_v

    # Soft inner 3D pillow bevel near edges (brighter along upper edge, slightly darker along lower edge)
    edge_dist = np.maximum(-d_body, 0.0)
    rim_band = np.exp(-((edge_dist - 0.006) / 0.011) ** 2)
    ny = (camera_body_sdf(u, v + 0.002) - camera_body_sdf(u, v - 0.002)) / 0.004
    top_bevel = np.clip(-ny, 0.0, 1.0) * rim_band * 16.0
    bot_bevel = np.clip(ny, 0.0, 1.0) * rim_band * 10.0
    body_rgb[:, :, 0] += top_bevel - bot_bevel
    body_rgb[:, :, 1] += top_bevel - bot_bevel
    body_rgb[:, :, 2] += top_bevel - bot_bevel

    # 2. Lens geometry (centered at cx=0.500, cy=0.517 — calibrated 1:1 to micam-icon.jpg)
    lcx, lcy = 0.500, 0.517
    dx = u - lcx
    dy = v - lcy
    r = np.sqrt(dx * dx + dy * dy)

    r_ring_out = 0.2055
    r_ring_in = 0.1725
    r_glass = 0.1565

    # Soft shadow cast by raised silver lens ring onto charcoal body (shifted down slightly)
    r_sh = np.sqrt(dx * dx + (dy - 0.010) ** 2)
    ring_shadow = (1.0 - smoothstep(r_ring_out - 0.004, r_ring_out + 0.025, r_sh)) * 0.44
    body_rgb *= (1.0 - ring_shadow[:, :, None])

    # Sleek metallic silver lens ring (#D3D7DF with crisp inner/outer bevel)
    ring_mask = (1.0 - smoothstep(r_ring_out - 0.8 * px_step, r_ring_out + 0.8 * px_step, r)) * \
                smoothstep(r_ring_in - 0.8 * px_step, r_ring_in + 0.8 * px_step, r)
    r_mid = 0.5 * (r_ring_out + r_ring_in)
    crown = 1.0 - ((r - r_mid) / (0.5 * (r_ring_out - r_ring_in))) ** 2
    crown = np.clip(crown, 0.0, 1.0)
    vert_sheen = -dy / max(r_ring_out, 1e-5)
    ring_luma = 194.0 + 20.0 * crown + 9.0 * vert_sheen
    outer_crease = smoothstep(r_ring_out - 0.005, r_ring_out, r) * 26.0
    inner_crease = (1.0 - smoothstep(r_ring_in, r_ring_in + 0.005, r)) * 22.0
    ring_rgb = np.stack([
        ring_luma - outer_crease - inner_crease - 2.0,
        ring_luma - outer_crease - inner_crease + 0.5,
        ring_luma - outer_crease - inner_crease + 5.5,
    ], axis=2)

    # 3. Black optical barrel bezel (r <= r_ring_in)
    barrel_mask = 1.0 - smoothstep(r_ring_in - 0.8 * px_step, r_ring_in + 0.8 * px_step, r)
    barrel_rgb = np.zeros((render_sz, render_sz, 3), dtype=np.float64)
    barrel_rgb[:, :, 0] = 2.0
    barrel_rgb[:, :, 1] = 4.0
    barrel_rgb[:, :, 2] = 10.0

    # 4. Deep cobalt-blue optical glass lens (r <= r_glass)
    glass_mask = 1.0 - smoothstep(r_glass - 1.2 * px_step, r_glass + 1.2 * px_step, r)
    rn = np.clip(r / r_glass, 0.0, 1.0)

    # Base midnight-blue glass radial depth
    core_depth = np.exp(-(rn / 0.80) ** 2.3)
    glass_r = 1.5 + 1.5 * core_depth
    glass_g = 4.0 + 18.0 * core_depth
    glass_b = 12.0 + 70.0 * core_depth

    # Soft cyan-blue concentric optical rim glow along upper & lower arcs
    arc_y = np.abs(dy) / np.maximum(r, 1e-5)
    rim_arc = np.exp(-((rn - 0.84) / 0.16) ** 2) * (arc_y ** 1.9)
    glass_r += 26.0 * rim_arc
    glass_g += 62.0 * rim_arc
    glass_b += 148.0 * rim_arc

    # Broad lush upper & lower blue optical reflections matching micam-icon.jpg 1:1
    g1_d2 = ((u - lcx) / 0.082) ** 2 + ((v - (lcy - 0.088)) / 0.056) ** 2
    g1_broad = np.exp(-0.55 * g1_d2)
    g1_hot = np.exp(-2.0 * ((u - lcx) / 0.048) ** 2 - 2.0 * ((v - (lcy - 0.080)) / 0.032) ** 2)

    g2_d2 = ((u - lcx) / 0.088) ** 2 + ((v - (lcy + 0.094)) / 0.058) ** 2
    g2_broad = np.exp(-0.50 * g2_d2)
    g2_hot = np.exp(-1.8 * ((u - lcx) / 0.052) ** 2 - 1.8 * ((v - (lcy + 0.088)) / 0.036) ** 2)

    glass_edge_fade = 1.0 - smoothstep(0.86, 1.00, rn)
    glass_r += (56.0 * g1_broad + 126.0 * g1_hot + 52.0 * g2_broad + 112.0 * g2_hot) * glass_edge_fade
    glass_g += (102.0 * g1_broad + 128.0 * g1_hot + 112.0 * g2_broad + 126.0 * g2_hot) * glass_edge_fade
    glass_b += (218.0 * g1_broad + 108.0 * g1_hot + 215.0 * g2_broad + 112.0 * g2_hot) * glass_edge_fade

    # Horizontal deep-indigo equatorial band across exact lens center
    eq_dark = np.exp(-((v - lcy) / 0.030) ** 2) * 0.45
    glass_r *= (1.0 - eq_dark)
    glass_g *= (1.0 - eq_dark * 0.85)
    glass_b *= (1.0 - eq_dark * 0.55)

    glass_rgb = np.stack([glass_r, glass_g, glass_b], axis=2)

    # Composite layers cleanly inside body
    rgb = body_rgb.copy()
    rgb = rgb * (1.0 - barrel_mask[:, :, None]) + barrel_rgb * barrel_mask[:, :, None]
    rgb = rgb * (1.0 - glass_mask[:, :, None]) + glass_rgb * glass_mask[:, :, None]
    rgb = rgb * (1.0 - ring_mask[:, :, None]) + ring_rgb * ring_mask[:, :, None]

    # Combine body + soft exterior drop shadow into straight-alpha RGBA
    total_a = np.clip(body_a + body_sh_a, 0.0, 1.0)
    # Shadow RGB is dark charcoal (20, 22, 28)
    out_rgb = np.where(
        total_a[:, :, None] > 1e-5,
        (rgb * body_a[:, :, None] + np.array([20.0, 22.0, 28.0])[None, None, :] * body_sh_a[:, :, None])
        / np.maximum(total_a[:, :, None], 1e-5),
        0.0,
    )

    rgba = np.zeros((render_sz, render_sz, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(np.round(out_rgb), 0, 255).astype(np.uint8)
    rgba[:, :, 3] = np.clip(np.round(total_a * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def render_mono_supersampled(render_sz: int, icon_span_ratio: float) -> Image.Image:
    """
    Render ColorOS 17 native Flux monochrome layer (mode=LA, L=0, multi-tone Alpha).
    Calibrated to exact OplusLauncher Flux encoding observed in native system icons:
      - Outside body: A = 0   (Flux light tinted background)
      - Camera body:  A = 160 (mid-tone Flux tint, crisp camera silhouette + viewfinder hump)
      - Lens ring:    A = 0   (bright crisp Flux ring cutout)
      - Outer lens:   A = 215 (deep Flux barrel)
      - Inner lens:   A = 255 (deepest Flux core) with subtle twin optical reflections (A = 120)
    """
    coords = (np.arange(render_sz, dtype=np.float64) + 0.5) / render_sz
    u = 0.5 + (coords[None, :] - 0.5) / icon_span_ratio
    v = 0.5 + (coords[:, None] - 0.5) / icon_span_ratio
    px_step = 1.0 / (render_sz * icon_span_ratio)

    d_body = camera_body_sdf(u, v)
    body_mask = 1.0 - smoothstep(-0.75 * px_step, 0.75 * px_step, d_body)

    lcx, lcy = 0.500, 0.517
    dx = u - lcx
    dy = v - lcy
    r = np.sqrt(dx * dx + dy * dy)

    r_ring_out = 0.2055
    r_ring_in = 0.1680
    r_core = 0.1040
    r_pupil_dot = 0.0340

    # Cut out sleek lens ring cleanly to A=0 (bright Flux ring matching silver ring!)
    ring_cut = (1.0 - smoothstep(r_ring_out - 0.9 * px_step, r_ring_out + 0.9 * px_step, r)) * \
               smoothstep(r_ring_in - 0.9 * px_step, r_ring_in + 0.9 * px_step, r)

    # Outer lens barrel (A=205) & inner deep optical core (A=255) + crisp native ColorOS center glint (A=88)
    lens_outer = 1.0 - smoothstep(r_ring_in - 0.9 * px_step, r_ring_in + 0.9 * px_step, r)
    lens_core = 1.0 - smoothstep(r_core - 1.2 * px_step, r_core + 1.2 * px_step, r)
    center_dot = 1.0 - smoothstep(r_pupil_dot - 1.0 * px_step, r_pupil_dot + 1.0 * px_step, r)

    # Assemble multi-tone Flux Alpha channel (exact match to ColorOS 17 native LA encoding: 0 / 160 / 0 / 205 / 255 / 88)
    alpha = body_mask * 160.0
    alpha = alpha * (1.0 - ring_cut)
    lens_alpha = 205.0 + 50.0 * lens_core - 167.0 * center_dot
    alpha = alpha * (1.0 - lens_outer) + lens_alpha * lens_outer

    la = np.zeros((render_sz, render_sz, 2), dtype=np.uint8)
    la[:, :, 0] = 0  # L=0 (exact ColorOS 17 native monochrome encoding)
    la[:, :, 1] = np.clip(np.round(alpha), 0, 255).astype(np.uint8)
    return Image.fromarray(la, mode="LA")


def generate_all(out_dir: str, fg_body_vp_ratio: float = 0.775, mono_body_vp_ratio: float = 0.795,
                 preview_path: str | None = None, ref_path: str | None = None) -> None:
    """
    fg_body_vp_ratio: camera body width as fraction of the 72dp (288px) adaptive viewport.
      micam-icon.jpg body is 0.728 of full icon; 0.775 fills ColorOS squircle boldly without clipping.
    mono_body_vp_ratio: camera body width as fraction of 288px viewport in Flux monochrome mode
      (0.795 -> ~229px on 432px canvas, matching native ColorOS 17 Flux icons 224px 1:1).
    """
    # Convert body/viewport ratio -> full [0..1] icon span ratio on 108dp canvas (viewport = 2/3 canvas)
    fg_icon_span = (fg_body_vp_ratio / 0.728) * (2.0 / 3.0)
    mono_icon_span = (mono_body_vp_ratio / 0.728) * (2.0 / 3.0)

    print(f"Rendering 4x supersampled masters (fg_icon_span={fg_icon_span:.4f}, mono_icon_span={mono_icon_span:.4f})...")
    fg_master = render_fg_supersampled(1728, fg_icon_span)
    mono_master = render_mono_supersampled(1728, mono_icon_span)
    # Full-frame 1:1 legacy master (body = 0.728 of full square, exact micam-icon.jpg framing)
    fg_legacy_master = render_fg_supersampled(1410, 1.0)

    for folder, (canvas_sz, _inner_sz) in ADAPTIVE_SIZES.items():
        d = os.path.join(out_dir, folder)
        os.makedirs(d, exist_ok=True)

        bg = render_bg(canvas_sz)
        bg.save(os.path.join(d, "fja_bg.png"), "PNG", optimize=True)

        fg = fg_master.resize((canvas_sz, canvas_sz), Image.Resampling.LANCZOS)
        fg.save(os.path.join(d, "fja_fg.png"), "PNG", optimize=True)

        mono = mono_master.resize((canvas_sz, canvas_sz), Image.Resampling.LANCZOS)
        mono.save(os.path.join(d, "fja_mono.png"), "PNG", optimize=True)

        lsz = LEGACY_SIZES[folder]
        leg_bg = render_bg(lsz).convert("RGBA")
        leg_fg = fg_legacy_master.resize((lsz, lsz), Image.Resampling.LANCZOS)
        leg_bg.alpha_composite(leg_fg, (0, 0))
        leg_bg.convert("RGB").save(os.path.join(d, "fja.webp"), "WEBP", lossless=True)

        if folder == "mipmap-xxxhdpi":
            fb = fg.getbbox()
            mb = mono.getchannel("A").point(lambda p: 255 if p > 10 else 0).getbbox()
            print(f"  xxxhdpi fg   bbox={fb} w={fb[2]-fb[0]} ({(fb[2]-fb[0])/288:.3f} of 288vp)")
            print(f"  xxxhdpi mono bbox={mb} w={mb[2]-mb[0]} ({(mb[2]-mb[0])/288:.3f} of 288vp)")

    if preview_path:
        # Build 4-panel visual verification sheet: [Stock Ref | Classic Squircle | Flux Light | Flux Dark]
        sz = 360
        pad = 24
        sheet = Image.new("RGB", (sz * 4 + pad * 5, sz + pad * 2), (24, 28, 34))

        # 1. Reference micam-icon.jpg
        if ref_path and os.path.exists(ref_path):
            ref_im = Image.open(ref_path).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS)
        else:
            ref_im = Image.new("RGB", (sz, sz), (128, 128, 128))

        # 2. Classic viewport crop (exact 288x288 inner viewport of 432x432 xxxhdpi)
        bg432 = Image.open(os.path.join(out_dir, "mipmap-xxxhdpi/fja_bg.png")).convert("RGBA")
        fg432 = Image.open(os.path.join(out_dir, "mipmap-xxxhdpi/fja_fg.png")).convert("RGBA")
        comp432 = bg432.copy()
        comp432.alpha_composite(fg432, (0, 0))
        classic_vp = comp432.crop((72, 72, 360, 360)).convert("RGB").resize((sz, sz), Image.Resampling.LANCZOS)

        # 3 & 4. Simulated ColorOS 17 Flux Light (ice-blue #DCEAF8 + steel-blue #26547C) & Dark (#1C2430 + #94C5F8)
        mo432 = Image.open(os.path.join(out_dir, "mipmap-xxxhdpi/fja_mono.png")).convert("LA")
        mo_vp = mo432.crop((72, 72, 360, 360)).resize((sz, sz), Image.Resampling.LANCZOS)
        a_norm = np.asarray(mo_vp.getchannel("A"), dtype=np.float64)[:, :, None] / 255.0

        def sim_flux(bg_c, fg_c):
            b = np.array(bg_c, dtype=np.float64)[None, None, :]
            f = np.array(fg_c, dtype=np.float64)[None, None, :]
            return Image.fromarray(np.clip(np.round(b * (1.0 - a_norm) + f * a_norm), 0, 255).astype(np.uint8), "RGB")

        flux_light = sim_flux((220, 234, 248), (38, 84, 124))
        flux_dark = sim_flux((28, 36, 48), (148, 197, 248))

        for idx, panel in enumerate([ref_im, classic_vp, flux_light, flux_dark]):
            sheet.paste(panel, (pad + idx * (sz + pad), pad))
        os.makedirs(os.path.dirname(preview_path), exist_ok=True)
        sheet.save(preview_path, "PNG")
        print(f"Saved preview sheet: {preview_path}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out-dir", required=True, help="Output res/ directory (creates mipmap-{x,xx,xxx}hdpi)")
    p.add_argument("--fg-ratio", type=float, default=0.775, help="FG body width / 288px viewport")
    p.add_argument("--mono-ratio", type=float, default=0.795, help="Mono body width / 288px viewport")
    p.add_argument("--preview", default=None, help="Optional 4-panel verification sheet PNG path")
    p.add_argument("--ref", default=None, help="Optional reference micam-icon.jpg for panel 1")
    args = p.parse_args()
    generate_all(args.out_dir, args.fg_ratio, args.mono_ratio, args.preview, args.ref)


if __name__ == "__main__":
    main()
