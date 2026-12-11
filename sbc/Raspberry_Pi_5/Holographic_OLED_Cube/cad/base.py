"""Generate the 3D-printable base for the Holographic OLED Cube.

Outputs (next to this script):
  base_body.stl  - holds the OLED module on four M2 posts
  base_lid.stl   - cap with a pocket that seats the cube directly on the OLED glass
  ../diagrams/base.png - exploded preview for the README

Usage:
  python -m venv .venv && .venv/bin/pip install manifold3d numpy matplotlib
  .venv/bin/python base.py

Coordinates: x = module width, y = toward the rear (y = 0 is the FPC edge,
which faces the viewer), z = up. Module dimensions come from the Waveshare
1.27inch RGB OLED Module DXF drawing.
"""

from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = Path(__file__).resolve().parent

# --- OLED module (Waveshare DXF) -------------------------------------------
PCB_W, PCB_D, PCB_T = 42.2, 29.0, 1.6
GLASS_ABOVE_PCB = 1.7  # 3.3 mm total thickness minus 1.6 mm PCB
HOLES = [(2.1, 2.1), (40.1, 2.1), (2.1, 26.9), (40.1, 26.9)]  # 38.0 x 24.8 pitch
PANEL = (4.25, 1.8, 33.7, 26.9)  # x, y, w, d
AA = (8.246, 6.62, 25.708, 19.28)  # active area x, y, w, d
AA_CX, AA_CY = AA[0] + AA[2] / 2, AA[1] + AA[3] / 2

# --- Cube and print parameters ---------------------------------------------
CUBE = 25.4  # set to 25.0 for a 25 mm cube
CLR = 0.3  # fit clearance
WALL = 2.0
FLOOR = 2.0
UNDER_PCB = 6.0  # room for the connector and parts on the back of the PCB
POST_D, POST_HOLE_D = 5.0, 2.3  # M2 x 8 pan-head machine screw passes through
BOSS_D, BOSS_H = 7.5, 4.5  # wider post foot that holds the nut trap
NUT_AF, NUT_DEPTH = 4.0 + 0.3, 3.6  # M2 hex nut (4 mm across flats, 1.6 mm thick)
LID_T = 3.0  # pocket depth that holds the cube
SKIRT = 3.0  # how far the lid skirt wraps over the body
CABLE_SLOT_W = 16.0

PCB_Z = FLOOR + UNDER_PCB  # bottom of the PCB
GLASS_Z = PCB_Z + PCB_T + GLASS_ABOVE_PCB  # top of the OLED glass
BODY_H = GLASS_Z + 0.1  # lid underside sits just above the glass


def box(x0, y0, z0, w, d, h):
    return Manifold.cube([w, d, h]).translate([x0, y0, z0])


def cyl(x, y, z0, dia, h):
    return Manifold.cylinder(h, dia / 2, dia / 2, 64).translate([x, y, z0])


def rounded_box(x0, y0, z0, w, d, h, r):
    cs = CrossSection.square([w - 2 * r, d - 2 * r]).translate([r, r]).offset(
        r, quality=48
    )
    return Manifold.extrude(cs, h).translate([x0, y0, z0])


# Body outline
IN_X0, IN_Y0 = -CLR, -CLR
IN_W, IN_D = PCB_W + 2 * CLR, PCB_D + 2 * CLR
OUT_X0, OUT_Y0 = IN_X0 - WALL, IN_Y0 - WALL
OUT_W, OUT_D = IN_W + 2 * WALL, IN_D + 2 * WALL


def make_body():
    body = rounded_box(OUT_X0, OUT_Y0, 0, OUT_W, OUT_D, BODY_H, 1.5)
    body -= box(IN_X0, IN_Y0, FLOOR, IN_W, IN_D, BODY_H)
    for hx, hy in HOLES:
        body += cyl(hx, hy, FLOOR - 0.01, POST_D, UNDER_PCB + 0.01)
        body += cyl(hx, hy, 0, BOSS_D, BOSS_H)
        body -= cyl(hx, hy, -1.0, POST_HOLE_D, PCB_Z + 2)
        # Hex nut trap opened from the underside; the nut seats at NUT_DEPTH
        # so an 8 mm screw through the 1.6 mm PCB fully engages it.
        hex_cs = CrossSection.circle(NUT_AF / 2 / np.cos(np.pi / 6), 6)
        body -= Manifold.extrude(hex_cs, NUT_DEPTH + 1).translate([hx, hy, -1.0])
    # Cable exit in the rear wall, below the PCB
    body -= box(
        PCB_W / 2 - CABLE_SLOT_W / 2, IN_Y0 + IN_D - 0.5, FLOOR, CABLE_SLOT_W, WALL + 1, UNDER_PCB
    )
    return body


def make_lid():
    cap_clr = 0.2
    lx0, ly0 = OUT_X0 - cap_clr - WALL, OUT_Y0 - cap_clr - WALL
    lw, ld = OUT_W + 2 * (cap_clr + WALL), OUT_D + 2 * (cap_clr + WALL)
    z_top = BODY_H + LID_T
    lid = rounded_box(lx0, ly0, BODY_H - SKIRT, lw, ld, LID_T + SKIRT, 2.5)
    lid -= rounded_box(
        OUT_X0 - cap_clr, OUT_Y0 - cap_clr, BODY_H - SKIRT - 1, OUT_W + 2 * cap_clr,
        OUT_D + 2 * cap_clr, SKIRT + 1, 1.5 + cap_clr,
    )
    # Cube pocket, centered on the active area, open down to the glass
    p = CUBE + CLR
    lid -= box(AA_CX - p / 2, AA_CY - p / 2, BODY_H - 1, p, p, LID_T + 2)
    # Cable exit continues through the skirt
    lid -= box(PCB_W / 2 - CABLE_SLOT_W / 2, ly0 + ld - WALL - 1, BODY_H - SKIRT - 1, CABLE_SLOT_W, WALL + 2, SKIRT + 1)
    return lid, z_top


def write_stl(manifold, path):
    mesh = manifold.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3]
    tri = np.asarray(mesh.tri_verts)
    a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    rec = np.zeros(len(tri), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, np.stack([a, b, c], axis=1)
    with open(path, "wb") as f:
        f.write(b"Holographic OLED Cube base".ljust(80, b"\0"))
        f.write(np.uint32(len(tri)).tobytes())
        f.write(rec.tobytes())


def render(body, lid, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    def polys(m):
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3]
        return v[np.asarray(mesh.tri_verts)]

    explode = 14.0
    pcb = box(0, 0, PCB_Z, PCB_W, PCB_D, PCB_T)
    for hx, hy in HOLES:
        pcb -= cyl(hx, hy, PCB_Z - 1, 2.25, PCB_T + 2)
    pcb = pcb.translate([0, 0, explode * 0.5])
    panel = box(PANEL[0], PANEL[1], PCB_Z + PCB_T, PANEL[2], PANEL[3], GLASS_ABOVE_PCB)
    panel = panel.translate([0, 0, explode * 0.5])
    lid_e = lid.translate([0, 0, explode * 1.5])
    cube = box(AA_CX - CUBE / 2, AA_CY - CUBE / 2, GLASS_Z, CUBE, CUBE, CUBE).translate(
        [0, 0, explode * 2.5]
    )

    fig = plt.figure(figsize=(10, 8), dpi=150)
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    elev, azim = 24, -60
    eye = np.array([np.cos(np.radians(elev)) * np.cos(np.radians(azim)),
                    np.cos(np.radians(elev)) * np.sin(np.radians(azim)),
                    np.sin(np.radians(elev))])
    light = np.array([0.3, -0.6, 0.75])
    light /= np.linalg.norm(light)
    parts = [
        (body, (0.18, 0.18, 0.2), 1.0, "Body (black matte PLA)"),
        (pcb, (0.1, 0.35, 0.75), 1.0, "OLED module"),
        (panel, (0.05, 0.05, 0.08), 1.0, None),
        (lid_e, (0.25, 0.25, 0.28), 1.0, "Lid (black matte PLA)"),
        (cube, (0.6, 0.85, 1.0), 0.35, "Beam-splitter cube"),
    ]
    for m, color, alpha, _ in parts:
        tris = polys(m)
        nrm = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        if alpha == 1.0:  # back-face culling keeps the depth sort clean
            keep = nrm @ eye > 1e-6
            tris, nrm = tris[keep], nrm[keep]
        shade = 0.45 + 0.55 * np.clip(nrm @ light, 0, 1)
        fc = np.clip(np.outer(shade, color) + 0.08, 0, 1)
        pc = Poly3DCollection(tris, facecolors=fc, edgecolors="none", alpha=alpha)
        ax.add_collection3d(pc)
    # Half-mirror diagonal inside the cube: top at the viewer side (-y), bottom at the rear,
    # so light rising from the OLED is reflected toward the viewer.
    cz = GLASS_Z + explode * 2.5
    y0, y1 = AA_CY - CUBE / 2, AA_CY + CUBE / 2
    x0, x1 = AA_CX - CUBE / 2, AA_CX + CUBE / 2
    mirror = [[(x0, y0, cz + CUBE), (x1, y0, cz + CUBE), (x1, y1, cz), (x0, y1, cz)]]
    ax.add_collection3d(Poly3DCollection(mirror, facecolors=(0.8, 0.9, 1.0), alpha=0.5, edgecolors=(0.4, 0.6, 0.8)))

    ax.set_xlim(-14, 56)
    ax.set_ylim(-20, 50)
    ax.set_zlim(-4, 66)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    fig.subplots_adjust(0, 0, 0.78, 1)
    from mpl_toolkits.mplot3d import proj3d

    def to_fig(x, y, z):
        px, py, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
        return fig.transFigure.inverted().transform(ax.transData.transform((px, py)))

    xr = OUT_X0 + OUT_W
    anchors = [
        ((AA_CX + CUBE / 2, AA_CY, cz + CUBE * 0.7), parts[4][3]),
        ((xr + 2.2, AA_CY, BODY_H + explode * 1.5 + LID_T / 2), parts[3][3]),
        ((PCB_W, PCB_D / 2, PCB_Z + explode * 0.5 + PCB_T / 2), parts[1][3]),
        ((xr, OUT_Y0 + OUT_D / 2, BODY_H * 0.4), parts[0][3]),
    ]
    for (x, y, z), text in anchors:
        fx, fy = to_fig(x, y, z)
        fig.text(0.80, fy, text, va="center", fontsize=11, color="0.15")
        fig.patches.append(matplotlib.patches.FancyArrowPatch(
            (0.795, fy), (fx + 0.005, fy), transform=fig.transFigure, arrowstyle="-",
            color="0.5", lw=0.8))
    # Light path: up from the OLED, reflected at the half mirror toward the viewer
    ray_color = (1.0, 0.6, 0.0)
    oled = to_fig(AA_CX, AA_CY, GLASS_Z + explode * 0.5)
    hit = to_fig(AA_CX, AA_CY, cz + CUBE / 2)
    out = to_fig(AA_CX, AA_CY - CUBE / 2 - 16, cz + CUBE / 2)
    for start, end, style in ((oled, hit, "-"), (hit, out, "-|>,head_length=8,head_width=4")):
        fig.patches.append(matplotlib.patches.FancyArrowPatch(
            start, end, transform=fig.transFigure, arrowstyle=style, color=ray_color,
            lw=2.2, shrinkA=0, shrinkB=0, zorder=10))
    fig.text(out[0] - 0.01, out[1] - 0.01, "light to viewer", ha="right", va="top", fontsize=11, color=(0.8, 0.45, 0.0))

    fx, fy = to_fig(AA_CX, OUT_Y0 - 6, 0)
    fig.text(fx, fy - 0.03, "viewer side", ha="center", fontsize=11, color="0.3")
    fig.savefig(path, transparent=False, facecolor="white")


def main():
    body = make_body()
    lid, _ = make_lid()
    write_stl(body, HERE / "base_body.stl")
    # Print the lid upside down: flip so its top face lies on the bed
    lid_print = lid.mirror([0, 0, 1])
    lid_print = lid_print.translate([0, 0, -lid_print.bounding_box()[2]])
    write_stl(lid_print, HERE / "base_lid.stl")
    out = HERE.parent / "diagrams"
    out.mkdir(exist_ok=True)
    render(body, lid, out / "base.png")
    for name, m in (("body", body), ("lid", lid)):
        bb = m.bounding_box()
        print(f"{name}: {bb[3]-bb[0]:.1f} x {bb[4]-bb[1]:.1f} x {bb[5]-bb[2]:.1f} mm, volume {m.volume()/1000:.1f} cm3")


if __name__ == "__main__":
    main()
