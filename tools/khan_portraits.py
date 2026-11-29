"""Illustrated portraits of the Kazakh khans for the "Казахское ханство" era of Дәуір.

No authentic likenesses of these khans survive, so each portrait is an artistic image built from one
template: a frontal bust in flat, cel-shaded colour, the era-6 palette of the site (deep teal night,
mint rim light) with a gold koshkar-muiz rosette behind the head. Khans differ by age, beard,
headwear, robe and fur. Run: python3 khans.py OUT_DIR  ->  OUT_DIR/<slug>.svg
"""
import math, os, sys, random

W, H = 800, 1000
CX = 400
BG0, BG1, BG2 = '#05121A', '#0F323B', '#1E5B63'
MINT = '#86E6DC'
GOLD, GOLD_D = '#E3B65A', '#9C7430'
NIGHT = '#060914'

SKIN = {'l': ('#D9A27A', '#B47852', '#7E4E33'), 'm': ('#CB9067', '#A56A45', '#6E422B'), 'd': ('#B97D55', '#93603D', '#5F3923')}
HAIR = {'black': ('#1B1512', '#3A2C24'), 'pepper': ('#4A4642', '#8A847C'), 'grey': ('#8F8A84', '#C9C3BA'), 'white': ('#C9C4BC', '#EEEAE2')}


def P(*pts):
    return ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)


def mirror(pts):
    return [(2 * CX - x, y) for x, y in pts]


def rosette(cx, cy, r, color, op):
    """A koshkar-muiz (ram's horn) rosette: four double scrolls around a ring."""
    out = [f'<g opacity="{op}" fill="none" stroke="{color}" stroke-linecap="round">',
           f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke-width="3"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{r * .93}" stroke-width="1.2"/>',
           f'<circle cx="{cx}" cy="{cy}" r="{r * .55}" stroke-width="1.2" stroke-dasharray="2 10"/>']
    for k in range(8):
        a = k * math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        def t(u, v):
            return cx + u * ca - v * sa, cy + u * sa + v * ca
        r0, r1 = r * .6, r * .9
        for s in (1, -1):
            p0 = t(r0, 0); p1 = t(r1 * .92, s * r * .05); p2 = t(r1, s * r * .2); p3 = t(r1 * .8, s * r * .26)
            p4 = t(r1 * .72, s * r * .16); p5 = t(r1 * .8, s * r * .12)
            out.append(f'<path d="M{p0[0]:.1f},{p0[1]:.1f} C{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f} S{p4[0]:.1f},{p4[1]:.1f} {p5[0]:.1f},{p5[1]:.1f}" stroke-width="2.4"/>')
    out.append('</g>')
    return '\n'.join(out)


def ornament_band(path_id, color, scale=1.0):
    """Gold running triangles along a path (used on lapels and hat stripes)."""
    return f'<use href="#{path_id}" stroke="{color}" stroke-width="{10 * scale}" stroke-dasharray="{3 * scale} {5 * scale}" fill="none"/>'


def fur_edge(pts, rng, len_=16, col1='#5A3C26', col2='#9B7652', n_per=3, width=2.2):
    """Tufted fur along a polyline: many short strokes outward."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        steps = max(1, int(L / 5))
        for i in range(steps):
            f = i / steps
            x, y = x0 + dx * f, y0 + dy * f
            for _ in range(n_per):
                l = len_ * (.5 + rng.random() * .8)
                a = (rng.random() - .5) * .9
                ex = x + (nx * math.cos(a) - ny * math.sin(a)) * l
                ey = y + (ny * math.cos(a) + nx * math.sin(a)) * l
                c = col2 if rng.random() < .35 else col1
                out.append(f'<path d="M{x:.1f},{y:.1f} Q{(x + ex) / 2 + (rng.random() - .5) * 6:.1f},{(y + ey) / 2:.1f} {ex:.1f},{ey:.1f}" stroke="{c}" stroke-width="{width * (.6 + rng.random() * .7):.1f}" stroke-linecap="round" fill="none"/>')
    return '\n'.join(out)


def portrait(k):
    rng = random.Random(k['slug'])
    sk, skm, skd = SKIN[k.get('skin', 'm')]
    hc, hl = HAIR[k['hair']]
    fw = k.get('fw', 100)          # half face width
    robe, robe_d, robe_l = k['robe']
    fur = k.get('fur')             # (dark, light) or None
    age = k.get('age', 'mid')
    hat = k['hat']
    ty = 385                       # brim line
    o = []
    o.append(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="110 30 580 725" width="{W}" height="{H}">
<defs>
  <radialGradient id="bg" cx="50%" cy="38%" r="75%">
    <stop offset="0" stop-color="{BG2}"/><stop offset=".45" stop-color="{BG1}"/><stop offset="1" stop-color="{BG0}"/>
  </radialGradient>
  <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1">
    <stop offset=".72" stop-color="{NIGHT}" stop-opacity="0"/><stop offset="1" stop-color="{NIGHT}" stop-opacity=".7"/>
  </linearGradient>
  <radialGradient id="halo" cx="50%" cy="50%" r="50%">
    <stop offset="0" stop-color="{MINT}" stop-opacity=".22"/><stop offset=".6" stop-color="{MINT}" stop-opacity=".07"/><stop offset="1" stop-color="{MINT}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="robeG" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{robe_d}"/><stop offset=".55" stop-color="{robe}"/><stop offset="1" stop-color="{robe_l}"/>
  </linearGradient>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="{rng.randint(1, 99)}" result="n"/>
    <feColorMatrix in="n" type="matrix" values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 .55 0"/>
    <feComposite in2="SourceGraphic" operator="in"/>
    <feBlend in="SourceGraphic" mode="overlay"/>
  </filter>
  <filter id="soft"><feGaussianBlur stdDeviation="6"/></filter>
''')
    # face outline (frontal), reused for clipping the shading
    jaw = k.get('jaw', .8)
    face_pts = [(CX - fw, ty - 30), (CX - fw * 1.02, ty + 70), (CX - fw * .97, ty + 125), (CX - fw * jaw, ty + 180),
                (CX - fw * .45, ty + 218), (CX, ty + 232)]
    def face_path():
        L = face_pts
        R = mirror(L[::-1])[1:]
        return (f'M{L[0][0]},{L[0][1]} C{L[0][0] - 4},{L[0][1] + 40} {L[1][0]},{L[1][1] - 30} {L[1][0]},{L[1][1]} '
                f'C{L[1][0] + 1},{L[1][1] + 25} {L[2][0] - 2},{L[2][1] - 15} {L[2][0]},{L[2][1]} '
                f'C{L[2][0] + 6},{L[2][1] + 25} {L[3][0] - 6},{L[3][1] - 18} {L[3][0]},{L[3][1]} '
                f'C{L[3][0] + 14},{L[3][1] + 22} {L[4][0] - 20},{L[4][1] - 6} {L[4][0]},{L[4][1]} '
                f'C{L[4][0] + 16},{L[4][1] + 9} {L[5][0] - 22},{L[5][1]} {L[5][0]},{L[5][1]} '
                f'C{R[0][0] - 22 + 44},{R[0][1]} {R[0][0] - 16},{R[0][1] + 9} {R[0][0]},{R[0][1]} '
                f'C{R[0][0] + 20},{R[0][1] - 6} {R[1][0] - 14},{R[1][1] + 22} {R[1][0]},{R[1][1]} '
                f'C{R[1][0] + 6},{R[1][1] - 18} {R[2][0] - 6},{R[2][1] + 25} {R[2][0]},{R[2][1]} '
                f'C{R[2][0] + 2},{R[2][1] - 15} {R[3][0] - 1},{R[3][1] + 25} {R[3][0]},{R[3][1]} '
                f'C{R[3][0]},{R[3][1] - 30} {R[4][0] + 4},{R[4][1] + 40} {R[4][0]},{R[4][1]} Z')
    fp = face_path()
    o.append(f'<clipPath id="faceC"><path d="{fp}"/></clipPath>')
    # robe / shoulders
    sh = k.get('sh', 1.0)
    shoulder_L = [(-20, H + 20), (-10, 860), (60 * sh + 40, 770), (190, 712), (300, 680), (CX - 62, 650)]
    o.append(f'<clipPath id="robeC"><path d="M{P(*shoulder_L)} L{P(*mirror(shoulder_L[::-1]))} Z"/></clipPath>')
    o.append('</defs>')

    # ---- background
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    for _ in range(70):
        x, y, r = rng.random() * W, rng.random() * H * .7, .6 + rng.random() * 1.4
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}" fill="{MINT}" opacity="{.15 + rng.random() * .35:.2f}"/>')
    o.append(rosette(CX, 430, 330, GOLD, .22))
    o.append(rosette(CX, 430, 250, MINT, .10))
    o.append(f'<circle cx="{CX}" cy="430" r="300" fill="url(#halo)"/>')
    # distant steppe line
    o.append(f'<path d="M0,820 C140,790 260,805 380,786 C520,764 640,800 800,778 L800,1000 L0,1000 Z" fill="{BG0}" opacity=".7"/>')

    # ---- neck
    o.append(f'<path d="M{CX - 55},{ty + 170} L{CX - 60},{ty + 300} L{CX + 60},{ty + 300} L{CX + 55},{ty + 170} Z" fill="{skm}"/>')
    o.append(f'<path d="M{CX - 55},{ty + 205} C{CX - 20},{ty + 250} {CX + 20},{ty + 250} {CX + 55},{ty + 205} L{CX + 60},{ty + 300} L{CX - 60},{ty + 300} Z" fill="{skd}" opacity=".55"/>')

    # ---- robe
    o.append(f'<path d="M{P(*shoulder_L)} L{P(*mirror(shoulder_L[::-1]))} Z" fill="url(#robeG)"/>')
    # inner shirt and lapels (V)
    shirt = k.get('shirt', '#E9E1CE')
    o.append(f'<path d="M{CX - 70},652 L{CX},800 L{CX + 70},652 Z" fill="{shirt}"/>')
    o.append(f'<path d="M{CX - 70},652 L{CX},800 L{CX + 70},652 Z" fill="{NIGHT}" opacity=".18"/>')
    if k.get('inner'):
        o.append(f'<path d="M{CX - 46},660 L{CX},760 L{CX + 46},660 Z" fill="{k["inner"]}"/>')
    lap_L = [(CX - 72, 648), (CX - 30, 760), (CX - 4, 1000)]
    o.append(f'<path id="lapL" d="M{P(*lap_L)}" stroke="{GOLD_D}" stroke-width="22" fill="none"/>')
    o.append(f'<path id="lapR" d="M{P(*mirror(lap_L))}" stroke="{GOLD_D}" stroke-width="22" fill="none"/>')
    o.append(f'<path d="M{P(*lap_L)}" stroke="{GOLD}" stroke-width="10" stroke-dasharray="4 6" fill="none"/>')
    o.append(f'<path d="M{P(*mirror(lap_L))}" stroke="{GOLD}" stroke-width="10" stroke-dasharray="4 6" fill="none"/>')
    # robe folds and ornament on the chest
    o.append(f'<g clip-path="url(#robeC)" fill="none" stroke="{robe_d}" stroke-width="5" opacity=".7">'
             f'<path d="M150,1000 C170,900 200,820 240,760"/><path d="M640,1000 C630,900 600,820 560,760"/>'
             f'<path d="M260,1000 C262,920 280,850 300,800"/><path d="M540,1000 C538,920 520,850 500,800"/></g>')
    for s in (-1, 1):
        x0 = CX + s * 165
        o.append(f'<g transform="translate({x0},880) scale({s},1)" fill="none" stroke="{GOLD}" stroke-width="4" opacity=".85" stroke-linecap="round">'
                 f'<path d="M0,0 C-30,-30 -60,0 -40,20 C-28,32 -12,22 -18,10"/><path d="M0,0 C30,-30 60,0 40,20 C28,32 12,22 18,10"/><path d="M0,0 L0,60"/></g>')
    # rim light on the robe edge
    o.append(f'<path d="M{P(*shoulder_L[1:])}" stroke="{MINT}" stroke-width="4" fill="none" opacity=".55"/>')
    # belt hint
    if k.get('belt'):
        o.append(f'<rect x="0" y="965" width="{W}" height="40" fill="{GOLD_D}"/><rect x="{CX - 34}" y="958" width="68" height="50" rx="8" fill="{GOLD}"/>')
    # fur collar
    if fur:
        fd, fl = fur
        collar = [(40, 860), (120, 780), (230, 718), (CX - 95, 690)]
        o.append(f'<path d="M{P(*collar)} L{CX - 72},648 L{CX - 70},700 L{CX - 70},1000 L0,1000 L0,880 Z" fill="{fd}" opacity="0"/>')
        for side in (collar, mirror(collar)):
            band_top = side
            band_bot = [(x + (10 if x < CX else -10), y + 60) for x, y in side]
            o.append(f'<path d="M{P(*band_top)} L{P(*band_bot[::-1])} Z" fill="{fd}"/>')
            o.append(fur_edge(band_top[::-1] if side is collar else band_top, rng, 18, fd, fl, 4, 2.4))
            o.append(fur_edge(band_bot, rng, 12, fd, fl, 3, 2.0))
        # lapel fur strips down the front
        for s in (-1, 1):
            strip = [(CX + s * 95, 690), (CX + s * 60, 800), (CX + s * 42, 1000)]
            o.append(f'<path d="M{P(*strip)}" stroke="{fd}" stroke-width="44" fill="none" stroke-linejoin="round"/>')
            o.append(fur_edge(strip, rng, 12, fd, fl, 3, 2))

    # ---- ears
    for s in (-1, 1):
        ex = CX + s * (fw + 6)
        o.append(f'<ellipse cx="{ex}" cy="{ty + 95}" rx="16" ry="34" fill="{skm}"/>')
        o.append(f'<path d="M{ex - s * 2},{ty + 72} C{ex + s * 10},{ty + 85} {ex + s * 8},{ty + 110} {ex - s * 2},{ty + 120}" stroke="{skd}" stroke-width="3" fill="none"/>')

    # ---- face
    o.append(f'<path d="{fp}" fill="{sk}"/>')
    # shading: key light from upper right, shadow on the left, cool rim on the far left
    o.append(f'<g clip-path="url(#faceC)">'
             f'<path d="M{CX - fw - 20},{ty - 60} C{CX - 30},{ty - 10} {CX - 70},{ty + 120} {CX - 20},{ty + 260} L{CX - fw - 40},{ty + 260} Z" fill="{skm}"/>'
             f'<path d="M{CX - fw - 20},{ty - 60} C{CX - 70},{ty} {CX - 95},{ty + 120} {CX - 70},{ty + 260} L{CX - fw - 40},{ty + 260} Z" fill="{skd}" opacity=".45"/>'
             f'<path d="M{CX - fw - 4},{ty - 40} C{CX - fw - 8},{ty + 60} {CX - fw},{ty + 150} {CX - fw * .5},{ty + 222}" stroke="{MINT}" stroke-width="7" fill="none" opacity=".45"/>'
             f'<ellipse cx="{CX + 52}" cy="{ty + 108}" rx="26" ry="14" fill="#E8A486" opacity=".22"/>'
             f'<ellipse cx="{CX - 52}" cy="{ty + 108}" rx="24" ry="13" fill="#C27A62" opacity=".2"/>'
             f'</g>')
    # cheekbone line
    for s in (-1, 1):
        o.append(f'<path d="M{CX + s * (fw - 14)},{ty + 98} C{CX + s * (fw - 26)},{ty + 118} {CX + s * (fw - 40)},{ty + 126} {CX + s * (fw - 58)},{ty + 128}" stroke="{skd}" stroke-width="2.4" fill="none" opacity=".5"/>')

    # ---- eyes
    ey = ty + 62
    lid = k.get('lid', 1.0)
    for s in (-1, 1):
        ex = CX + s * 44
        o.append(f'<path d="M{ex - 22},{ey + 2} C{ex - 10},{ey - 9 * lid} {ex + 12},{ey - 9 * lid} {ex + 24},{ey + 1} C{ex + 10},{ey + 8} {ex - 10},{ey + 8} {ex - 22},{ey + 2} Z" fill="#EFE6D6"/>')
        o.append(f'<clipPath id="eye{s}"><path d="M{ex - 22},{ey + 2} C{ex - 10},{ey - 9 * lid} {ex + 12},{ey - 9 * lid} {ex + 24},{ey + 1} C{ex + 10},{ey + 8} {ex - 10},{ey + 8} {ex - 22},{ey + 2} Z"/></clipPath>')
        o.append(f'<g clip-path="url(#eye{s})"><circle cx="{ex + 1}" cy="{ey + 1}" r="8.5" fill="#2A1A12"/><circle cx="{ex + 1}" cy="{ey + 1}" r="4.2" fill="#0B0705"/><circle cx="{ex + 4}" cy="{ey - 2}" r="1.8" fill="#FFFFFF" opacity=".85"/></g>')
        # upper lid line and epicanthic fold
        o.append(f'<path d="M{ex - 24},{ey + 3} C{ex - 10},{ey - 10 * lid} {ex + 12},{ey - 10 * lid} {ex + 26},{ey}" stroke="#1E120C" stroke-width="3.6" fill="none" stroke-linecap="round"/>')
        o.append(f'<path d="M{ex - 18},{ey - 9} C{ex - 4},{ey - 15} {ex + 12},{ey - 14} {ex + 24},{ey - 6}" stroke="{skd}" stroke-width="2" fill="none" opacity=".6"/>')
        o.append(f'<path d="M{ex - 14},{ey + 9} C{ex - 2},{ey + 13} {ex + 10},{ey + 12} {ex + 18},{ey + 7}" stroke="{skd}" stroke-width="1.6" fill="none" opacity=".45"/>')
        if age in ('old', 'mid'):
            o.append(f'<path d="M{ex + s * 30},{ey - 2} l{s * 10},-4 M{ex + s * 30},{ey + 4} l{s * 11},2" stroke="{skd}" stroke-width="1.6" opacity=".55"/>')
        if age == 'old':
            o.append(f'<path d="M{ex - 14},{ey + 18} C{ex - 2},{ey + 24} {ex + 10},{ey + 23} {ex + 18},{ey + 16}" stroke="{skd}" stroke-width="1.6" fill="none" opacity=".5"/>')
    # brows
    bw = k.get('brow', 7)
    btilt = k.get('btilt', 6)
    bcol = hc
    for s in (-1, 1):
        bx = CX + s * 44
        a, b = (bx - s * 30, ey - 20 + btilt * .2), (bx + s * 30, ey - 26 - btilt)
        o.append(f'<path d="M{CX + s * 14},{ey - 18} C{bx - s * 6},{ey - 28 - bw * .4} {bx + s * 14},{ey - 32 - btilt} {CX + s * 76},{ey - 22 - btilt * .6} '
                 f'C{bx + s * 14},{ey - 26 - btilt + bw * .5} {bx - s * 4},{ey - 22 - bw * .2 + bw * .7} {CX + s * 14},{ey - 14} Z" fill="{bcol}"/>')
    if age == 'old':
        o.append(f'<path d="M{CX - 40},{ty - 8} C{CX - 10},{ty - 14} {CX + 10},{ty - 14} {CX + 40},{ty - 8} M{CX - 30},{ty + 4} C{CX - 10},{ty} {CX + 10},{ty} {CX + 30},{ty + 4}" stroke="{skd}" stroke-width="1.8" fill="none" opacity=".45"/>')
    # ---- nose
    ny = ty + 128
    o.append(f'<path d="M{CX - 8},{ey - 6} C{CX - 12},{ey + 25} {CX - 18},{ny - 22} {CX - 22},{ny - 6} C{CX - 26},{ny + 4} {CX - 14},{ny + 8} {CX - 8},{ny + 4} '
             f'C{CX - 4},{ny + 9} {CX + 4},{ny + 9} {CX + 8},{ny + 4} C{CX + 14},{ny + 8} {CX + 26},{ny + 4} {CX + 22},{ny - 6} '
             f'C{CX + 20},{ny - 16} {CX + 14},{ny - 20} {CX + 10},{ny - 12}" fill="none" stroke="{skd}" stroke-width="2.6" stroke-linecap="round"/>')
    o.append(f'<path d="M{CX - 8},{ey - 6} C{CX - 12},{ey + 25} {CX - 18},{ny - 22} {CX - 22},{ny - 6} L{CX - 6},{ny - 6} C{CX - 4},{ny - 30} {CX - 2},{ey + 10} {CX + 2},{ey - 6} Z" fill="{skm}" opacity=".85"/>')
    o.append(f'<ellipse cx="{CX + 6}" cy="{ny - 14}" rx="5" ry="9" fill="#F1C4A0" opacity=".35"/>')
    o.append(f'<path d="M{CX - 12},{ny + 2} C{CX - 8},{ny + 6} {CX - 4},{ny + 6} {CX - 2},{ny + 3} M{CX + 12},{ny + 2} C{CX + 8},{ny + 6} {CX + 4},{ny + 6} {CX + 2},{ny + 3}" stroke="#3E2416" stroke-width="2.6" fill="none"/>')
    # nasolabial folds
    nf = .55 if age == 'old' else (.4 if age == 'mid' else .2)
    for s in (-1, 1):
        o.append(f'<path d="M{CX + s * 28},{ny - 4} C{CX + s * 40},{ny + 18} {CX + s * 42},{ny + 34} {CX + s * 38},{ny + 52}" stroke="{skd}" stroke-width="2.4" fill="none" opacity="{nf}"/>')

    # ---- mouth
    my = ty + 172
    o.append(f'<path d="M{CX - 26},{my} C{CX - 12},{my - 5} {CX - 4},{my - 2} {CX},{my - 3} C{CX + 4},{my - 2} {CX + 12},{my - 5} {CX + 26},{my} C{CX + 12},{my + 2} {CX - 12},{my + 2} {CX - 26},{my} Z" fill="#7A3A2A"/>')
    o.append(f'<path d="M{CX - 22},{my + 1} C{CX - 10},{my + 15} {CX + 10},{my + 15} {CX + 22},{my + 1} C{CX + 10},{my + 5} {CX - 10},{my + 5} {CX - 22},{my + 1} Z" fill="#A65A44"/>')
    o.append(f'<path d="M{CX - 27},{my} C{CX - 10},{my + 3} {CX + 10},{my + 3} {CX + 27},{my}" stroke="#3A1810" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
    o.append(f'<path d="M{CX - 12},{my + 24} C{CX - 4},{my + 28} {CX + 4},{my + 28} {CX + 12},{my + 24}" stroke="{skd}" stroke-width="2" fill="none" opacity=".45"/>')

    # ---- beard and moustache
    beard = k.get('beard', 'none')
    def hairfill(d, col=hc, hi=hl, strands=26, y0=0, y1=0):
        s = [f'<path d="{d}" fill="{col}"/>']
        return ''.join(s)
    if beard != 'none':
        bl = {'short': 40, 'full': 75, 'long': 150, 'goatee': 70, 'pointed': 120}[beard]
        bwid = {'short': 1.0, 'full': 1.04, 'long': .95, 'goatee': .35, 'pointed': .9}[beard]
        cy0 = ty + 232
        if beard == 'goatee':
            d = (f'M{CX - 30},{my + 18} C{CX - 34},{cy0 - 4} {CX - 24},{cy0 + bl - 20} {CX},{cy0 + bl} '
                 f'C{CX + 24},{cy0 + bl - 20} {CX + 34},{cy0 - 4} {CX + 30},{my + 18} C{CX + 14},{my + 26} {CX - 14},{my + 26} {CX - 30},{my + 18} Z')
        else:
            sw = fw * bwid
            tipw = 10 if beard in ('pointed', 'long') else sw * .45
            d = (f'M{CX - sw + 4},{ty + 96} C{CX - sw * 1.04},{ty + 140} {CX - sw * .98},{ty + 200} {CX - sw * .85},{cy0 + bl * .45} '
                 f'C{CX - sw * .7},{cy0 + bl * .8} {CX - tipw * 1.6},{cy0 + bl} {CX - tipw},{cy0 + bl} '
                 f'C{CX - tipw * .4},{cy0 + bl + 14} {CX + tipw * .4},{cy0 + bl + 14} {CX + tipw},{cy0 + bl} '
                 f'C{CX + tipw * 1.6},{cy0 + bl} {CX + sw * .7},{cy0 + bl * .8} {CX + sw * .85},{cy0 + bl * .45} '
                 f'C{CX + sw * .98},{ty + 200} {CX + sw * 1.04},{ty + 140} {CX + sw - 4},{ty + 96} '
                 f'C{CX + sw * .86},{ty + 150} {CX + sw * .62},{ty + 168} {CX + 44},{my + 4} '
                 f'C{CX + 30},{my + 26} {CX - 30},{my + 26} {CX - 44},{my + 4} '
                 f'C{CX - sw * .62},{ty + 168} {CX - sw * .86},{ty + 150} {CX - sw + 4},{ty + 96} Z')
        o.append(f'<path d="{d}" fill="{hc}"/>')
        # strands
        for i in range(40):
            x = CX + (rng.random() - .5) * fw * 1.6 * bwid
            y = ty + 150 + rng.random() * (bl + 60)
            l = 14 + rng.random() * 26
            o.append(f'<path d="M{x:.1f},{y:.1f} q{(CX - x) * .06:.1f},{l * .5:.1f} {(CX - x) * .12:.1f},{l:.1f}" stroke="{hl}" stroke-width="1.6" opacity=".45" fill="none"/>')
        o.append(f'<path d="M{CX - fw * bwid},{ty + 120} C{CX - fw * bwid * 1.02},{ty + 175} {CX - fw * .85 * bwid},{cy0 + bl * .45} {CX - 10},{cy0 + bl}" stroke="{MINT}" stroke-width="3" fill="none" opacity=".35"/>' if beard != 'goatee' else '')
        # chin patch under the lip
        o.append(f'<path d="M{CX - 10},{my + 14} C{CX - 6},{my + 30} {CX + 6},{my + 30} {CX + 10},{my + 14} Z" fill="{hc}"/>')
    must = k.get('must', 'droop')
    if must != 'none':
        mlen = {'droop': 62, 'long': 92, 'thin': 30, 'up': 20}[must]
        if must == 'up':
            d = (f'M{CX},{ny + 10} C{CX - 20},{ny + 6} {CX - 40},{ny + 14} {CX - 52},{my - 8} C{CX - 60},{my - 16} {CX - 64},{my - 22} {CX - 58},{my - 26} '
                 f'C{CX - 50},{my - 10} {CX - 30},{my - 4} {CX},{my - 6} '
                 f'C{CX + 30},{my - 4} {CX + 50},{my - 10} {CX + 58},{my - 26} C{CX + 64},{my - 22} {CX + 60},{my - 16} {CX + 52},{my - 8} C{CX + 40},{ny + 14} {CX + 20},{ny + 6} {CX},{ny + 10} Z')
        else:
            thick = 6 if must == 'thin' else 12
            d = (f'M{CX},{ny + 10} C{CX - 22},{ny + 6} {CX - 36},{ny + 14} {CX - 40},{my - 2} '
                 f'C{CX - 44},{my + mlen * .3} {CX - 46},{my + mlen * .7} {CX - 42},{my + mlen * .6 + 6} '
                 f'C{CX - 34},{my + mlen * .5} {CX - 30},{my + thick} {CX - 20},{my + 2} C{CX - 10},{my - 2} {CX + 10},{my - 2} {CX + 20},{my + 2} '
                 f'C{CX + 30},{my + thick} {CX + 34},{my + mlen * .5} {CX + 42},{my + mlen * .6 + 6} '
                 f'C{CX + 46},{my + mlen * .7} {CX + 44},{my + mlen * .3} {CX + 40},{my - 2} C{CX + 36},{ny + 14} {CX + 22},{ny + 6} {CX},{ny + 10} Z')
        o.append(f'<path d="{d}" fill="{hc}"/>')
        o.append(f'<path d="M{CX + 6},{ny + 14} C{CX + 22},{ny + 14} {CX + 34},{ny + 22} {CX + 36},{my}" stroke="{hl}" stroke-width="2" fill="none" opacity=".5"/>')

    # ---- hair at the temples
    for s in (-1, 1):
        o.append(f'<path d="M{CX + s * fw},{ty - 20} C{CX + s * (fw + 4)},{ty + 20} {CX + s * (fw + 2)},{ty + 50} {CX + s * (fw - 6)},{ty + 70} L{CX + s * (fw - 14)},{ty - 20} Z" fill="{hc}"/>')

    # ---- hat
    o.append(hat_svg(hat, k, rng, ty, fw))

    # ---- finishing
    o.append(f'<rect width="{W}" height="{H}" fill="url(#floor)"/>')
    o.append(f'<rect width="{W}" height="{H}" fill="{NIGHT}" opacity=".12" filter="url(#grain)"/>')
    # vignette
    o.append(f'<radialGradient id="vg" gradientUnits="userSpaceOnUse" cx="400" cy="420" r="460"><stop offset=".55" stop-color="{NIGHT}" stop-opacity="0"/><stop offset="1" stop-color="{NIGHT}" stop-opacity=".5"/></radialGradient><rect width="{W}" height="{H}" fill="url(#vg)"/>')
    o.append('</svg>')
    return '\n'.join(o)


def hat_svg(hat, k, rng, ty, fw):
    o = []
    hc1, hc2 = k.get('hatcol', ('#8E2A26', '#5E1A1A'))
    fur = k.get('hatfur', ('#4A3121', '#8C6A48'))
    bw = fw + 26
    if hat in ('konk', 'konk_owl'):
        top = ty - 250
        body = f'M{CX - bw + 6},{ty - 10} C{CX - bw + 20},{ty - 120} {CX - 50},{top + 30} {CX - 6},{top} C{CX},{top - 4} {CX},{top - 4} {CX + 6},{top} C{CX + 50},{top + 30} {CX + bw - 20},{ty - 120} {CX + bw - 6},{ty - 10} Z'
        o.append(f'<path d="{body}" fill="{hc1}"/>')
        o.append(f'<path d="M{CX - bw + 6},{ty - 10} C{CX - bw + 20},{ty - 120} {CX - 50},{top + 30} {CX - 6},{top} C{CX - 30},{top + 60} {CX - 70},{ty - 100} {CX - 60},{ty - 10} Z" fill="{hc2}" opacity=".8"/>')
        o.append(f'<path d="M{CX - bw + 6},{ty - 10} C{CX - bw + 20},{ty - 120} {CX - 50},{top + 30} {CX - 6},{top}" stroke="{MINT}" stroke-width="4" fill="none" opacity=".5"/>')
        # gold seams and ornament
        for s in (-1, 0, 1):
            o.append(f'<path d="M{CX + s * 70},{ty - 14} C{CX + s * 50},{ty - 110} {CX + s * 20},{top + 60} {CX},{top + 6}" stroke="{GOLD}" stroke-width="3" fill="none" opacity=".85"/>')
        o.append(f'<path d="M{CX - 40},{ty - 70} C{CX - 30},{ty - 110} {CX - 6},{ty - 110} {CX},{ty - 86} C{CX + 6},{ty - 110} {CX + 30},{ty - 110} {CX + 40},{ty - 70}" stroke="{GOLD}" stroke-width="4" fill="none"/>')
        o.append(f'<circle cx="{CX}" cy="{top + 4}" r="9" fill="{GOLD}"/>')
        # upturned front flaps, as on the classic khan's hat
        for s in (-1, 1):
            o.append(f'<path d="M{CX + s * 8},{ty - 14} L{CX + s * (bw - 4)},{ty - 14} L{CX + s * (bw + 8)},{ty - 92} C{CX + s * 80},{ty - 60} {CX + s * 30},{ty - 50} {CX + s * 8},{ty - 14} Z" fill="{hc1}" stroke="{GOLD}" stroke-width="5" stroke-linejoin="round"/>')
            o.append(f'<path d="M{CX + s * 30},{ty - 24} L{CX + s * (bw - 16)},{ty - 24} L{CX + s * (bw - 8)},{ty - 70}" stroke="{GOLD}" stroke-width="2.4" fill="none" stroke-dasharray="3 5"/>')
        o.append(f'<rect x="{CX - bw - 4}" y="{ty - 26}" width="{2 * bw + 8}" height="34" rx="12" fill="{fur[0]}"/>')
        o.append(fur_edge([(CX - bw - 4, ty - 24), (CX + bw + 4, ty - 24)], rng, 10, fur[0], fur[1], 3, 2))
        o.append(fur_edge([(CX + bw + 4, ty + 8), (CX - bw - 4, ty + 8)], rng, 9, fur[0], fur[1], 3, 2))
        if hat == 'konk_owl':
            # үкі — an owl-feather tuft
            for i in range(9):
                a = -math.pi / 2 + (i - 4) * .12
                l = 70 + rng.random() * 30
                x2, y2 = CX + math.cos(a) * l, top + math.sin(a) * l
                o.append(f'<path d="M{CX},{top + 2} Q{(CX + x2) / 2 + (i - 4) * 3},{(top + y2) / 2} {x2:.1f},{y2:.1f}" stroke="#EDE6D6" stroke-width="{5 - abs(i - 4) * .4:.1f}" stroke-linecap="round" fill="none"/>')
                o.append(f'<path d="M{CX},{top + 2} Q{(CX + x2) / 2 + (i - 4) * 3},{(top + y2) / 2} {x2:.1f},{y2:.1f}" stroke="#6E6152" stroke-width="1.2" stroke-dasharray="2 6" fill="none"/>')
    elif hat == 'borik':
        top = ty - 150
        o.append(f'<path d="M{CX - bw + 10},{ty - 20} C{CX - bw + 10},{top} {CX + bw - 10},{top} {CX + bw - 10},{ty - 20} Z" fill="{hc1}"/>')
        o.append(f'<path d="M{CX - bw + 10},{ty - 20} C{CX - bw + 10},{top} {CX - 20},{top} {CX - 10},{top + 10} C{CX - 60},{top + 40} {CX - 70},{ty - 60} {CX - 50},{ty - 20} Z" fill="{hc2}" opacity=".8"/>')
        o.append(f'<path d="M{CX - bw + 30},{ty - 50} C{CX - 40},{top + 30} {CX + 40},{top + 30} {CX + bw - 30},{ty - 50}" stroke="{GOLD}" stroke-width="3" fill="none"/>')
        o.append(f'<path d="M{CX},{top + 18} L{CX},{ty - 40}" stroke="{GOLD}" stroke-width="3"/>')
        o.append(f'<circle cx="{CX}" cy="{top + 16}" r="8" fill="{GOLD}"/>')
        # thick fur band
        o.append(f'<path d="M{CX - bw - 14},{ty + 14} C{CX - bw - 20},{ty - 50} {CX + bw + 20},{ty - 50} {CX + bw + 14},{ty + 14} C{CX + 80},{ty + 2} {CX - 80},{ty + 2} {CX - bw - 14},{ty + 14} Z" fill="{fur[0]}"/>')
        arc = [(CX + (bw + 14) * math.cos(a), ty - 30 - 30 * math.sin(a) * 0 + (abs(math.cos(a)) * 30)) for a in [math.pi - i * math.pi / 20 for i in range(21)]]
        o.append(fur_edge(arc, rng, 16, fur[0], fur[1], 4, 2.4))
        o.append(fur_edge([(CX + bw + 14, ty + 14), (CX, ty + 4), (CX - bw - 14, ty + 14)], rng, 12, fur[0], fur[1], 3, 2.2))
        if k.get('plume'):
            o.append(f'<path d="M{CX + 50},{top + 30} C{CX + 70},{top - 40} {CX + 110},{top - 70} {CX + 120},{top - 90} C{CX + 100},{top - 40} {CX + 80},{top} {CX + 60},{top + 36} Z" fill="#EDE6D6"/>')
    elif hat == 'helmet':
        top = ty - 210
        steel, steel_d = '#7F8C92', '#3E4A50'
        o.append(f'<path d="M{CX - bw},{ty - 4} C{CX - bw},{ty - 120} {CX - 40},{top + 40} {CX},{top} C{CX + 40},{top + 40} {CX + bw},{ty - 120} {CX + bw},{ty - 4} Z" fill="{steel}"/>')
        o.append(f'<path d="M{CX - bw},{ty - 4} C{CX - bw},{ty - 120} {CX - 40},{top + 40} {CX},{top} C{CX - 30},{top + 70} {CX - 60},{ty - 90} {CX - 52},{ty - 4} Z" fill="{steel_d}"/>')
        o.append(f'<path d="M{CX + 20},{top + 40} C{CX + 50},{ty - 140} {CX + 70},{ty - 90} {CX + 72},{ty - 30}" stroke="#D9E4E6" stroke-width="7" fill="none" opacity=".55" stroke-linecap="round"/>')
        o.append(f'<path d="M{CX - bw},{ty - 4} C{CX - bw},{ty - 120} {CX - 40},{top + 40} {CX},{top}" stroke="{MINT}" stroke-width="4" fill="none" opacity=".55"/>')
        for s in (-1, 1):
            o.append(f'<path d="M{CX + s * 18},{top + 30} C{CX + s * 40},{ty - 140} {CX + s * 60},{ty - 80} {CX + s * 64},{ty - 8}" stroke="{GOLD_D}" stroke-width="3" fill="none"/>')
        o.append(f'<rect x="{CX - bw - 2}" y="{ty - 30}" width="{2 * bw + 4}" height="30" rx="6" fill="{GOLD_D}"/>')
        o.append(f'<rect x="{CX - bw - 2}" y="{ty - 22}" width="{2 * bw + 4}" height="12" fill="{GOLD}" opacity=".9"/>')
        o.append(f'<path d="M{CX - bw},{ty - 16} L{CX + bw},{ty - 16}" stroke="{GOLD_D}" stroke-width="6" stroke-dasharray="4 12"/>')
        # spike and plume
        o.append(f'<path d="M{CX - 8},{top + 4} L{CX},{top - 60} L{CX + 8},{top + 4} Z" fill="{GOLD}"/>')
        if k.get('plume'):
            o.append(f'<path d="M{CX},{top - 50} C{CX - 30},{top - 110} {CX - 80},{top - 120} {CX - 110},{top - 100} C{CX - 70},{top - 90} {CX - 40},{top - 70} {CX - 4},{top - 40} Z" fill="{k["plume"]}"/>')
        # nasal guard
        o.append(f'<path d="M{CX - 6},{ty - 4} L{CX - 5},{ty + 52} L{CX + 5},{ty + 52} L{CX + 6},{ty - 4} Z" fill="{steel}" stroke="{steel_d}" stroke-width="2"/>')
        # mail aventail over ears and neck
        for s in (-1, 1):
            av = f'M{CX + s * (bw - 2)},{ty - 6} C{CX + s * (bw + 8)},{ty + 80} {CX + s * (bw + 10)},{ty + 190} {CX + s * (bw - 20)},{ty + 270} L{CX + s * (fw - 30)},{ty + 280} C{CX + s * (fw + 4)},{ty + 200} {CX + s * (fw + 4)},{ty + 80} {CX + s * (fw - 4)},{ty - 6} Z'
            o.append(f'<path d="{av}" fill="{steel_d}"/>')
            for row in range(0, 270, 10):
                o.append(f'<path d="M{CX + s * (fw - 4)},{ty + row} L{CX + s * (bw + 6)},{ty + row}" stroke="#93A1A7" stroke-width="2" stroke-dasharray="3 3" opacity=".6"/>')
    elif hat == 'kalpak':
        top = ty - 230
        felt, felt_d = '#E6DED0', '#B9AF9E'
        o.append(f'<path d="M{CX - bw + 4},{ty - 10} C{CX - bw + 30},{ty - 100} {CX - 40},{top + 20} {CX},{top} C{CX + 40},{top + 20} {CX + bw - 30},{ty - 100} {CX + bw - 4},{ty - 10} Z" fill="{felt}"/>')
        o.append(f'<path d="M{CX - bw + 4},{ty - 10} C{CX - bw + 30},{ty - 100} {CX - 40},{top + 20} {CX},{top} C{CX - 40},{top + 60} {CX - 70},{ty - 80} {CX - 56},{ty - 10} Z" fill="{felt_d}"/>')
        o.append(f'<path d="M{CX - 50},{ty - 60} C{CX - 30},{ty - 120} {CX + 30},{ty - 120} {CX + 50},{ty - 60}" stroke="#2B2420" stroke-width="3" fill="none"/>')
        o.append(f'<path d="M{CX - 30},{ty - 100} C{CX - 10},{ty - 150} {CX + 10},{ty - 150} {CX + 30},{ty - 100}" stroke="#2B2420" stroke-width="3" fill="none"/>')
        # black velvet upturned brim, split at the front
        for s in (-1, 1):
            o.append(f'<path d="M{CX + s * 6},{ty + 4} L{CX + s * (bw + 10)},{ty + 4} C{CX + s * (bw + 18)},{ty - 30} {CX + s * (bw + 6)},{ty - 50} {CX + s * (bw - 6)},{ty - 56} L{CX + s * 14},{ty - 40} Z" fill="#1E1A1C" stroke="{GOLD_D}" stroke-width="3"/>')
    return '\n'.join(o)


KHANS = [
    dict(slug='kerey', hat='konk', age='old', hair='grey', beard='long', must='droop', robe=('#5A1A22', '#2C0C12', '#7E2A30'), fur=('#3E2A1C', '#8A6A4A'), hatcol=('#7E2329', '#4A1418'), fw=98, btilt=4, lid=.85),
    dict(slug='zhanibek', hat='borik', age='mid', hair='black', beard='full', must='droop', robe=('#1F2D5C', '#0E1530', '#33468A'), hatcol=('#23306A', '#141C42'), hatfur=('#2E2018', '#6E5038'), fw=102, btilt=8),
    dict(slug='burunduk', hat='helmet', age='mid', hair='black', beard='short', must='long', robe=('#1D4B45', '#0B2422', '#2E6B62'), fw=104, btilt=10, plume='#8E2A26', jaw=.86),
    dict(slug='kasym', hat='konk_owl', age='mid', hair='black', beard='pointed', must='droop', robe=('#7A5A1F', '#3E2C0C', '#A07A30'), fur=('#2A1C14', '#7A5A40'), hatcol=('#8E2A26', '#5E1A1A'), fw=104, btilt=9, belt=True),
    dict(slug='mamash', hat='borik', age='young', hair='black', beard='none', must='thin', robe=('#1E5B63', '#0C2C32', '#2E8088'), hatcol=('#5A1E2A', '#3A1018'), hatfur=('#3A2818', '#80603E'), fw=96, btilt=5, lid=1.05),
    dict(slug='tahir', hat='kalpak', age='young', hair='black', beard='goatee', must='thin', robe=('#4B2340', '#24101E', '#6A3458'), fw=96, btilt=2, lid=.9),
    dict(slug='khaknazar', hat='helmet', age='mid', hair='black', beard='full', must='droop', robe=('#1F2D5C', '#0E1530', '#33468A'), fw=106, btilt=8, plume='#EDE6D6', jaw=.85),
    dict(slug='tauekel', hat='helmet', age='mid', hair='black', beard='pointed', must='up', robe=('#6E1E24', '#360C10', '#922C32'), fw=102, btilt=11, plume='#86E6DC'),
    dict(slug='esim', hat='konk', age='mid', hair='black', beard='full', must='long', robe=('#1D4B45', '#0B2422', '#2E6B62'), fur=('#2E2018', '#7A5A40'), hatcol=('#1D4B45', '#0F2C28'), fw=108, btilt=9, jaw=.88),
    dict(slug='zhangir', hat='helmet', age='mid', hair='black', beard='short', must='droop', robe=('#7A5A1F', '#3E2C0C', '#A07A30'), fw=100, btilt=12, plume='#8E2A26', skin='d'),
    dict(slug='tauke', hat='konk_owl', age='old', hair='white', beard='long', must='droop', robe=('#1F2D5C', '#0E1530', '#33468A'), fur=('#D9D2C4', '#FFFFFF'), hatcol=('#23306A', '#141C42'), fw=98, btilt=3, lid=.8, skin='l'),
    dict(slug='abulkhair', hat='borik', age='mid', hair='pepper', beard='short', must='droop', robe=('#4B2340', '#24101E', '#6A3458'), hatcol=('#4B2340', '#2A1024'), hatfur=('#2A1C14', '#6E5038'), fw=104, btilt=7, plume=True),
    dict(slug='ablai', hat='konk_owl', age='mid', hair='pepper', beard='full', must='droop', robe=('#8E2A26', '#4E1214', '#B23A32'), fur=('#7A5328', '#C99A58'), hatcol=('#9A2E28', '#601A18'), fw=104, btilt=9, belt=True, inner='#3E7A70'),
    dict(slug='kenesary', hat='borik', age='mid', hair='black', beard='full', must='droop', robe=('#1D4B45', '#0B2422', '#2E6B62'), hatcol=('#1A1A1E', '#0C0C10'), hatfur=('#1C1410', '#5A4430'), fw=102, btilt=10, jaw=.88),
]

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    only = sys.argv[2:]
    for k in KHANS:
        if only and k['slug'] not in only:
            continue
        open(os.path.join(out, k['slug'] + '.svg'), 'w').write(portrait(k))
    print('ok')
