"""Draws the profile artwork: a waterfront city made from a year of GitHub
contributions, a poster for each project, and a train carrying the tools.

    GITHUB_TOKEN=... python city/build.py     fetch live data, then draw
    python city/build.py --data year.json     draw from {"2026-01-02": 16, ...}

Standard library only. Edit city/profile.json to change names, text and projects.
"""
import base64, datetime as dt, json, math, os, random, sys, urllib.request
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"
CFG = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))

NIGHT = dict(
    sky="#0b0a2a #2a1a66 #7a3390 #e0628f #ffb48a", water="#8a3f86 #35206b #120e36", ink="#fff3fb", soft="#d9c8f2",
    name="#ffe3f1", glow="#ff4fa3", moon="#fff0d2 #ffc7a0", cloud="#ff9cb8", far="#5b2f7e #3a2168",
    roof=["#54408f", "#4a3885", "#614a9c"], front="#3c2c78 #1d1549", side="#2a1e5c #150f38", dim="#8d78cc",
    lroof="#ffe9bd", lfront="#a04fc4 #ff7d92", lside="#5f2f9c #c24f8c", win="#ffe29a", lamp="#ffd28a", quay="#1a1240")
DAWN = dict(
    sky="#a9a8f0 #d3b6ee #f7c1da #ffd5c0 #fff0d2", water="#f6c9d4 #cdbbee #a9a8ea", ink="#35205f", soft="#54407f",
    name="#6a2c91", glow="#ffffff", moon="#fffdf2 #ffe6b8", cloud="#ffffff", far="#cfa9d8 #bb9bd6",
    roof=["#ffffff", "#fbf3ff", "#fff6f2"], front="#efe3fa #cdb9e8", side="#d2c0ea #b09cd6", dim="#a48fce",
    lroof="#ffe0a8", lfront="#ff8fa0 #ff6f7d", lside="#d95f94 #b84a8d", win="#fff4c9", lamp="#fff0b8", quay="#8f7cc0")

# ---------------------------------------------------------------- data

def fetch(user):
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": q, "variables": {"u": user}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": user})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit("GitHub API error: " + json.dumps(body["errors"]))
    weeks = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}

def grid(days):
    """[(week, weekday, date, count)], with weeks starting on Sunday."""
    dates = sorted(dt.date.fromisoformat(d) for d in days)
    first = dates[0] - dt.timedelta((dates[0].weekday() + 1) % 7)
    return [((d - first).days // 7, (d - first).days % 7, d, days[d.isoformat()]) for d in dates]

# ---------------------------------------------------------------- helpers

def grad(id, colors, kind="linear"):
    """Gradient from a space-separated list; 'none' fades the previous colour out."""
    cs, last, out = colors.split(), None, ""
    for i, c in enumerate(cs):
        col, op = (last, 0) if c == "none" else (c.split("/") + ["1"])[:2]
        last = col
        out += f'<stop offset="{i / (len(cs) - 1):.2f}" stop-color="{col}" stop-opacity="{op}"/>'
    at = ' x2="0" y2="1"' if kind == "linear" else ""
    return f'<{kind}Gradient id="{id}"{at}>{out}</{kind}Gradient>'

def poly(points, fill):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}Z" fill="{fill}"/>'

def text(x, y, size, fill, s, cls="b", extra=""):
    return f'<text class="{cls}" x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}"{extra}>{escape(s)}</text>'

def neon(x, y, size, s, tube, glow, width=10):
    """Text drawn as a lit neon tube."""
    at = f'class="n" x="{x}" y="{y}" font-size="{size}"'
    halo = f'fill="none" stroke="{glow}" stroke-linejoin="round"'
    return (f'<g class="hum"><text {at} {halo} stroke-width="{width * 2.4:.0f}" opacity=".5" filter="url(#blur)">{escape(s)}</text>'
            f'<text {at} {halo} stroke-width="{width * .5:.0f}" opacity=".45">{escape(s)}</text></g><text {at} fill="{tube}">{escape(s)}</text>')

def stars(rng, n, w, h, keep=(0, 0)):
    """Twinkling stars, leaving a clear area of size keep at the top left for text."""
    spots = [(rng.uniform(0, w), h * rng.random() ** 1.5) for _ in range(n)]
    return "".join(f'<g class="w{i % 3}"><circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice((.7, .9, 1.2, 1.8))}" fill="#fff" opacity="{rng.uniform(.3, .95):.2f}"/></g>'
                   for i, (x, y) in enumerate(spots) if x > keep[0] or y > keep[1])

def skyline(rng, w, base, lo, hi, fill):
    x, p = -10, f"M-10 {base}"
    while x < w + 10:
        b, h = rng.randint(14, 44), rng.randint(lo, hi)
        p += f"V{base - h}h{b}" if rng.random() < .8 else f"V{base - h}h{b // 2}v-{h // 3}h2v{h // 3}h{b // 2}"
        x += b
    return f'<path d="{p}V{base}Z" fill="{fill}"/>'

def svg(w, h, label, defs, body):
    css = ""
    for name in ("neon", "body"):
        b = base64.b64encode((HERE / "fonts" / f"{name}.woff2").read_bytes()).decode()
        css += f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{b})}}"
    css += (".n{font-family:neon,sans-serif}.b{font-family:body,'Segoe UI',Helvetica,Arial,sans-serif}"
            "@keyframes tw{0%,70%,100%{opacity:1}82%{opacity:.3}}@keyframes hum{0%,91%,94%,97%,100%{opacity:1}92.5%,95.5%{opacity:.35}}"
            "@keyframes go{to{transform:translateX(-1200px)}}@keyframes fall{to{transform:translateY(60px)}}"
            "@keyframes bob{50%{transform:translateY(-6px)}}@keyframes scan{50%{transform:translateX(250px)}}"
            "@keyframes rip{50%{transform:translateX(5px)}}@keyframes drift{50%{transform:translateX(46px)}}"
            ".w0{animation:tw 6s infinite}.w1{animation:tw 8s -3s infinite}.w2{animation:tw 11s -6s infinite}.hum{animation:hum 11s infinite}"
            ".go{animation:go 40s linear infinite}.fall{animation:fall 1.4s linear infinite}.bob{animation:bob 6s ease-in-out infinite}"
            ".scan{animation:scan 7s ease-in-out infinite}.rip{animation:rip 4s ease-in-out infinite}.drift{animation:drift 60s ease-in-out infinite}"
            "@media(prefers-reduced-motion:reduce){*{animation:none!important}.move{display:none}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}"><style>{css}</style>'
            f'<defs><filter id="blur" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="9"/></filter>'
            f'<clipPath id="card"><rect width="{w}" height="{h}" rx="22"/></clipPath>{defs}</defs><g clip-path="url(#card)">{body}</g></svg>')

# ---------------------------------------------------------------- the city

W, H, HORIZON = 1200, 720, 418
OX, OY, WX, WY, DX, DY = 44, 508, 19, -1.7, 11.5, 7.6   # back-left corner, then the step per week and per weekday

def pt(w, d, z=0):
    return OX + w * WX + d * DX, OY + w * WY + d * DY - z

def block(w, d, z, roof, front, side):
    a, b = .08, .92
    return (poly([pt(w+a, d+a), pt(w+a, d+b), pt(w+a, d+b, z), pt(w+a, d+a, z)], side)
            + poly([pt(w+a, d+b), pt(w+b, d+b), pt(w+b, d+b, z), pt(w+a, d+b, z)], front)
            + poly([pt(w+a, d+a, z), pt(w+b, d+a, z), pt(w+b, d+b, z), pt(w+a, d+b, z)], roof))

def panes(w, d, z, rng, cols, step, groups, skip):
    """Windows on the front wall and the side wall, as path data."""
    out = [""] * groups
    for wall, n in ((0, cols), (1, max(1, cols - 1))):
        for r in range(int((z - 7) // step)):
            for c in range(n):
                if rng.random() < skip: continue
                s0, s1, lo = .14 + .72 * (c + .16) / n, .14 + .72 * (c + .84) / n, 5 + r * step
                f = (lambda s, h: pt(w + s, d + .92, h)) if not wall else (lambda s, h: pt(w + .08, d + s, h))
                q = (f(s0, lo), f(s1, lo), f(s1, lo + step * .55), f(s0, lo + step * .55))
                out[rng.randrange(groups)] += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "Z"
    return out

def city(days, t, night):
    cells, rng = grid(days), random.Random(11)
    weeks = max(c[0] for c in cells) + 1
    total, active = sum(c[3] for c in cells), sum(1 for c in cells if c[3])
    peak = max(cells, key=lambda c: c[3])
    edge = lambda x: OY + 7.7 * DY + (x - OX - 7.7 * DX) / WX * WY      # waterline below a given x
    nice = lambda d: f"{d.day} {d:%b}"
    s = [f'<rect width="{W}" height="{HORIZON + 2}" fill="url(#sky)"/>']
    if night:
        s.append(stars(rng, 190, W, 330, (800, 250)))
        s.append('<path class="move" d="M0 0L-90 -30" stroke="url(#trail)" stroke-width="2.4" stroke-linecap="round" opacity="0"><animateMotion dur="13s" repeatCount="indefinite" keyPoints="0;1;1" keyTimes="0;.09;1" calcMode="linear" path="M660 40L1130 197"/>'
                 '<animate attributeName="opacity" dur="13s" repeatCount="indefinite" values="0;1;0;0" keyTimes="0;.03;.09;1"/></path>')
    mx, my = 846, 268
    s.append(f'<circle cx="{mx}" cy="{my}" r="330" fill="url(#halo)"/><circle cx="{mx}" cy="{my}" r="112" fill="url(#moon)"/>')
    if night:
        s.append(f'<g fill="#e8a184" opacity=".3"><circle cx="{mx-38}" cy="{my-34}" r="22"/><circle cx="{mx+34}" cy="{my+10}" r="15"/><circle cx="{mx+4}" cy="{my-66}" r="10"/><circle cx="{mx-54}" cy="{my+26}" r="11"/><circle cx="{mx+58}" cy="{my-38}" r="8"/></g>')
    for x, y, w, o in ((640, 306, 250, .5), (900, 232, 260, .42), (1010, 330, 270, .5), (20, 322, 300, .38), (330, 366, 330, .4), (990, 118, 180, .22)):
        s.append(f'<g class="drift" fill="{t["cloud"]}" opacity="{o}"><rect x="{x}" y="{y}" width="{w}" height="9" rx="4.5"/><rect x="{x + w * .2:.0f}" y="{y - 8}" width="{w * .5:.0f}" height="11" rx="5.5"/><rect x="{x + w * .34:.0f}" y="{y + 7}" width="{w * .5:.0f}" height="7" rx="3.5"/></g>')
    s.append(skyline(rng, W, HORIZON, 26, 92, "url(#far1)") + skyline(rng, W, HORIZON, 10, 56, "url(#far2)"))
    s.append("".join(f'<rect x="{rng.randint(0, W)}" y="{HORIZON - rng.randint(5, 42)}" width="2" height="2" fill="{t["win"]}" opacity="{rng.uniform(.3, .9):.1f}"/>' for _ in range(110)))
    s.append(f'<rect y="{HORIZON}" width="{W}" height="{H - HORIZON}" fill="url(#water)"/>')

    # moonlight and tower light on the water, cut into ripples
    r = "".join(f'<rect x="{mx - k / 2 + rng.randint(-14, 14):.0f}" y="{y}" width="{k:.0f}" height="4" rx="2" opacity="{.8 - (y - HORIZON) / 310:.2f}"/>'
                for y in range(HORIZON + 6, H - 72, 11) for k in [rng.uniform(50, 120) + (y - HORIZON) * .32])
    s.append(f'<g class="rip" fill="{t["moon"].split()[1]}">{r}</g>')
    lit = [(pt(w + .5, d + .5)[0], 60 + 165 * math.sqrt(n / max(peak[3], 1))) for w, d, _, n in cells if n]
    s.append('<g mask="url(#ripples)">' + "".join(
        f'<ellipse cx="{x:.0f}" cy="{edge(x) + 8:.0f}" rx="{22 + z * .08:.0f}" ry="{z * .62:.0f}" fill="url(#shine)"/>' for x, z in lit) + "</g>")

    # sailing boat
    s.append(f'<g class="move"><g><animateMotion dur="90s" repeatCount="indefinite" path="M-60 662L1260 640"/><path d="M-22 0H24L15 11H-13Z" fill="{t["quay"]}"/><path d="M1 -3V-44L23 -3Z" fill="{t["name"]}"/><path d="M-2 -3V-36L-17 -3Z" fill="{t["cloud"]}"/><circle cy="4" cx="-8" r="1.8" fill="{t["lamp"]}"/></g></g>')

    # quay with lamps
    q = [pt(-.7, -.5), pt(weeks + .7, -.5), pt(weeks + .7, 7.7), pt(-.7, 7.7)]
    s.append(poly([q[3], q[2], (q[2][0], q[2][1] + 11), (q[3][0], q[3][1] + 11)], t["quay"]) + poly([q[0], q[3], (q[3][0], q[3][1] + 11), (q[0][0], q[0][1] + 9)], t["quay"]))
    s.append(poly(q, "url(#front)"))

    # one block per day, drawn back to front
    for w, d, date, n in sorted(cells, key=lambda c: (-c[0], c[1])):
        if not n:
            z = 7 + rng.random() ** 2.2 * 50
            s.append(block(w, d, z, rng.choice(t["roof"]), "url(#front)", "url(#side)"))
            if z > 14: s.append(f'<path d="{panes(w, d, z, rng, 2, 8, 1, .45)[0]}" fill="{t["dim"]}" opacity=".38"/>')
            continue
        z = 60 + 165 * math.sqrt(n / peak[3])
        x, y = pt(w + .5, d + .5)
        s.append(f'<ellipse cx="{x:.0f}" cy="{y - z * .45:.0f}" rx="{38 + z * .2:.0f}" ry="{z * .75:.0f}" fill="url(#bloom)"/>'
                 + block(w, d, z, t["lroof"], "url(#lfront)", "url(#lside)")
                 + "".join(f'<path class="w{i}" d="{p}" fill="{t["win"]}"/>' for i, p in enumerate(panes(w, d, z, rng, 3, 10, 3, .13)) if p)
                 + f'<path d="M{x:.1f} {y - z:.1f}v-15" stroke="{t["lroof"]}" stroke-width="1.6"/><circle class="w{w % 3}" cx="{x:.1f}" cy="{y - z - 16:.1f}" r="2.6" fill="{t["glow"] if night else t["lfront"].split()[1]}"/>')
    for k in range(0, weeks + 1, 2):
        x, y = pt(k, 7.55)
        s.append(f'<path d="M{x:.1f} {y:.1f}v-12" stroke="{t["soft"]}" stroke-width="1"/><circle cx="{x:.1f}" cy="{y - 13:.1f}" r="8" fill="url(#aura)"/><circle cx="{x:.1f}" cy="{y - 13:.1f}" r="2" fill="{t["lamp"]}"/>')

    seen = cells[0][2].month
    for w, d, date, n in cells:
        if d == 0 and date.month != seen:
            seen, (x, y) = date.month, pt(w + .5, 7.7)
            s.append(text(x, y + 36, 17, t["soft"], f"{date:%b}", extra=' text-anchor="middle"'))
    if peak[3]:
        x, y = pt(peak[0] + .5, peak[1] + .5, 60 + 165)
        end = x > W - 330
        s.append(text(x + (-14 if end else 14), y - 14, 20, t["ink"], f"Brightest day, {nice(peak[2])}: {peak[3]}", extra=' text-anchor="end"' if end else ""))

    s.append(neon(54, 138, 104, CFG["name"], t["name"], t["glow"]))
    s += [text(60, 188 + i * 37, 29, t["ink"], line) for i, line in enumerate(CFG["tagline"])]
    s.append(text(1150, 680, 27, t["ink"], f'{total:,} contribution{"s" * (total != 1)} on {active} day{"s" * (active != 1)}', extra=' text-anchor="end"'))
    s.append(text(54, 680, 20, t["ink"], "Every block is a day. The bright towers are days I contributed."))

    defs = (grad("sky", t["sky"]) + grad("water", t["water"]) + grad("moon", t["moon"]) + grad("front", t["front"]) + grad("side", t["side"])
            + grad("lfront", t["lfront"]) + grad("lside", t["lside"]) + grad("far1", t["far"].split()[0] + "/.75 " + t["cloud"] + "/.35") + grad("far2", t["far"].split()[1] + " " + t["far"].split()[0])
            + grad("halo", t["moon"].split()[1] + "/.6 " + t["moon"].split()[1] + "/.22 " + t["moon"].split()[1] + "/.06 none", "radial")
            + grad("bloom", t["lfront"].split()[1] + "/.5 " + t["lfront"].split()[1] + "/.16 none", "radial") + grad("aura", t["lamp"] + "/.55 " + t["lamp"] + "/.18 none", "radial") + grad("shine", t["win"] + " " + t["lfront"].split()[1] + "/.6 none", "radial")
            + '<linearGradient id="trail"><stop stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
            + '<pattern id="stripe" width="120" height="9" patternUnits="userSpaceOnUse"><path d="M0 3Q30 0 60 3T120 3V7Q90 5 60 7T0 7Z" fill="#fff"/></pattern>'
            + f'<mask id="ripples" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect class="rip" x="-10" width="{W + 20}" height="{H}" fill="url(#stripe)"/></mask>')
    return svg(W, H, f'{CFG["name"]}. A city of the past year: {total} contributions on {active} days.', defs, "".join(s))

# ---------------------------------------------------------------- posters, 680 x 460 with the picture above y = 300

def art_market(rng, c):
    s, bids, asks = "", 250, 250
    for i in range(13):
        h1, h2 = 14 + i * 13 + rng.randint(0, 16), 14 + i * 14 + rng.randint(0, 16)
        s += f'<rect x="{322 - i * 27}" y="{300 - h1}" width="23" height="{h1}" rx="3" fill="url(#m1)"/><rect x="{349 + i * 27}" y="{300 - h2}" width="23" height="{h2}" rx="3" fill="url(#m2)"/>'
    y, p = 150, "M-10 128"
    for x in range(20, 700, 22):
        y = max(52, min(196, y + rng.randint(-26, 26) + (110 - y) * .16)); p += f"L{x} {y:.0f}"
    return (grad("m1", "#7df0e0 #2b6fb0/.25") + grad("m2", "#ff8fc0 #8a3fb0/.25") + s
            + f'<path d="{p}" fill="none" stroke="#ffe29a" stroke-width="11" opacity=".22" stroke-linejoin="round"/><path d="{p}" fill="none" stroke="#fff0c4" stroke-width="3" stroke-linejoin="round"/>')

def art_earth(rng, c):
    return (grad("e1", "#c4fbff #3f9be0 #2a3f9e") + grad("e2", "#8fe3ff/.75 #5a8cff/.25 none", "radial")
            + '<clipPath id="e3"><circle cx="340" cy="330" r="190"/></clipPath><circle cx="340" cy="330" r="310" fill="url(#e2)"/>'
            '<ellipse cx="340" cy="250" rx="318" ry="74" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1.6" transform="rotate(-9 340 250)"/>'
            '<circle cx="340" cy="330" r="190" fill="url(#e1)"/><g clip-path="url(#e3)"><g fill="#8ff0b4" opacity=".85"><path d="M196 214q50-52 104-38 26 14 4 38-34 8-38 40-30 34-52 6-34-10-18-46ZM372 168q54-16 92 22 40 30 34 78-24 22-46-6-10-34-44-30-50-20-36-64ZM300 262q40-10 54 20-6 40-34 40-34-26-20-60Z"/></g>'
            '<g fill="#fff" opacity=".6"><rect x="230" y="196" width="150" height="8" rx="4"/><rect x="350" y="232" width="130" height="8" rx="4"/><rect x="190" y="262" width="110" height="7" rx="4"/></g></g>'
            '<path d="M26 300A318 74 -9 0 0 654 200" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="2"/>'
            '<g class="move"><circle r="16" fill="#ffd9a0" opacity=".25"><animateMotion dur="12s" repeatCount="indefinite" path="M26 300A318 74 -9 0 0 654 200"/></circle><circle r="6" fill="#fff0cf"><animateMotion dur="12s" repeatCount="indefinite" path="M26 300A318 74 -9 0 0 654 200"/></circle></g>')

def art_news(rng, c):
    line = lambda x, y, w, f="#5b3f86", o=.5: f'<rect x="{x}" y="{y}" width="{w}" height="8" rx="4" fill="{f}" opacity="{o}"/>'
    s = '<g transform="rotate(7 340 200)"><rect x="196" y="46" width="320" height="330" rx="8" fill="#b98bc9"/></g><g transform="rotate(-5 340 200)"><rect x="176" y="40" width="328" height="340" rx="8" fill="#fff1e2"/><rect x="200" y="62" width="280" height="26" rx="5" fill="#45286f"/>'
    s += '<rect x="200" y="106" width="130" height="92" rx="6" fill="url(#n1)"/><circle cx="292" cy="136" r="15" fill="#fff0d2"/><path d="M200 192l38-40 30 26 26-18 36 32v6H200Z" fill="#5b3f86"/>'
    for i in range(12):
        s += line(348, 108 + i * 16, 132 - rng.randint(0, 34)) + (line(200, 212 + i * 16, 130 - rng.randint(0, 34)) if i < 6 else "")
    s += line(348, 140, 88, "#ff6f91", 1) + line(376, 188, 74, "#ff6f91", 1) + line(200, 228, 82, "#3fb8a6", 1) + line(348, 236, 96, "#3fb8a6", 1) + "</g>"
    return (grad("n1", "#ffb48a #ff6f91") + grad("n2", "#fff/.55 none") + s
            + '<g class="scan"><circle cx="236" cy="150" r="58" fill="#fff" opacity=".22"/><circle cx="236" cy="150" r="58" fill="none" stroke="#ffe29a" stroke-width="8"/><path d="M278 192l46 48" stroke="#ffe29a" stroke-width="14" stroke-linecap="round"/></g>')

def art_clinical(rng, c):
    s = '<circle cx="340" cy="156" r="230" fill="url(#c1)"/>'
    for x, y, r, hit in ((70, 74, -8, 2), (512, 52, 7, 1), (486, 190, -5, 3)):
        s += f'<path d="M{x + 60} {y + 60}Q{(x + 400) / 2} {y + 20} 340 156" stroke="#ffe29a" stroke-width="2" stroke-dasharray="3 8" stroke-linecap="round" fill="none" opacity=".9"/>'
        s += f'<g class="bob" style="animation-delay:-{hit}s"><g transform="rotate({r} {x + 55} {y + 60})"><rect x="{x}" y="{y}" width="112" height="126" rx="9" fill="#f3ecff"/>'
        s += "".join(f'<rect x="{x + 15}" y="{y + 18 + k * 18}" width="{82 if k != 4 else 50}" height="8" rx="4" fill="{"#ffb84d" if k == hit else "#a99ad6"}"/>' for k in range(5)) + "</g></g>"
    p = "M196 156H284L302 156 316 112 340 214 362 90 380 176 392 156H484"
    return (grad("c1", "#b79bff/.55 #7a5cff/.15 none", "radial") + s + '<rect x="196" y="76" width="288" height="160" rx="26" fill="#1c1450" opacity=".82"/><path d="M300 234l-10 34 44-34Z" fill="#1c1450" opacity=".82"/>'
            + f'<path d="{p}" fill="none" stroke="#ff7fb0" stroke-width="13" opacity=".28" stroke-linejoin="round"/><path d="{p}" fill="none" stroke="#ffd3e4" stroke-width="4" stroke-linejoin="round"/>')

def art_canopy(rng, c):
    s = '<path d="M500 66L250 330H600Z" fill="url(#t3)"/><g class="bob"><g transform="rotate(24 500 60)"><rect x="482" y="42" width="36" height="36" rx="6" fill="#fff1e2"/><g fill="#6fa8ff" stroke="#dff" stroke-width="1.5"><rect x="420" y="48" width="54" height="24"/><rect x="526" y="48" width="54" height="24"/></g><circle cx="500" cy="84" r="8" fill="#a5f0b8"/></g></g>'
    x = -14
    for i in range(10):
        w, h = rng.randint(58, 84), rng.randint(60, 150) if i not in (0, 3, 7) else rng.randint(130, 178)
        y = 306 - h
        s += f'<rect x="{x}" y="{y}" width="{w}" height="{h + 20}" fill="url(#t{1 + i % 2})"/>'
        s += "".join(f'<rect x="{x + 10 + a * 17}" y="{y + 16 + b * 21}" width="8" height="11" rx="1.5" fill="#ffe29a" opacity="{rng.choice((.18, .3, .95))}"/>' for a in range((w - 14) // 17) for b in range(h // 21))
        for k in range(3 if i % 3 != 2 else 0):
            cx, r = x + w * (.2 + .3 * k), rng.randint(11, 17)
            s += f'<path d="M{cx:.0f} {y}v-12" stroke="#5a3b6b" stroke-width="3"/><circle cx="{cx:.0f}" cy="{y - 8 - r}" r="{r}" fill="{("#7fe3a0", "#54c48d", "#a5f0b8")[k]}"/><circle cx="{cx - r * .3:.0f}" cy="{y - 11 - r}" r="{r * .5:.0f}" fill="#d6ffdf" opacity=".5"/>'
        x += w + 2
    return grad("t1", "#5a3b9e #2a1c62") + grad("t2", "#46307f #21164f") + grad("t3", "#a5f0b8/.6 #a5f0b8/.05") + s

def art_rain(rng, c):
    # the pattern repeats every 60 units, so the fall loops without a jump
    drops = "".join(f'<path d="M{x} {y + k * 60}l-5 20"/>' for x, y in [(84 + i * 15 + rng.randint(0, 8), i * 23 % 60) for i in range(37)] for k in range(-1, 5))
    cloud = lambda x, y, k, f, o: f'<path transform="translate({x} {y}) scale({k})" d="M0 60a34 34 0 0 1 10-66 58 58 0 0 1 108-16 44 44 0 0 1 70 32 27 27 0 0 1-4 50Z" fill="{f}" opacity="{o}"/>'
    return (grad("r1", "#7d8be8 #4a3f9e") + grad("r2", "#5a5cc0 #33297c") + grad("r3", "#3f3c94 #1f1858") + grad("r4", "#fff #b9b4f0") + grad("r5", "#ffd9a0/.6 #ffd9a0/.15 none", "radial")
            + '<circle cx="566" cy="84" r="190" fill="url(#r5)"/><circle cx="566" cy="84" r="46" fill="#ffe3b0"/>'
            '<path d="M-10 236Q120 150 260 222T520 196T700 226V330H-10Z" fill="url(#r1)"/><path d="M-10 266Q90 214 210 254T450 236T700 268V330H-10Z" fill="url(#r2)"/>'
            f'<clipPath id="rc"><rect x="60" y="100" width="600" height="190"/></clipPath><g clip-path="url(#rc)"><g class="fall" stroke="#cfe2ff" stroke-width="2.6" stroke-linecap="round" opacity=".75">{drops}</g></g>'
            '<path d="M-10 292Q130 246 300 284T700 270V340H-10Z" fill="url(#r3)"/>'
            + f'<g class="bob">{cloud(96, 66, 1.15, "url(#r4)", 1)}{cloud(372, 96, .9, "url(#r4)", .95)}{cloud(262, 58, 1.3, "url(#r4)", 1)}</g>')

SKIES = dict(market="#1a1150 #6a2f92 #d85f98", earth="#080a2c #17205e #3b3f9e", news="#4a1f73 #c9507f #ffab84",
             clinical="#1b1354 #44308f #8a63c8", canopy="#1d2468 #6b4aa6 #f08fa8", rain="#2c2f7a #6d6cc4 #d9a0cf")

def poster(p):
    rng, art = random.Random(p["art"]), p["art"]
    body = f'<rect width="680" height="460" fill="url(#sky)"/>{stars(rng, 46, 680, 190)}{globals()["art_" + art](rng, p["color"])}'
    body += '<rect y="236" width="680" height="224" fill="url(#fade)"/>'
    body += neon(34, 356, 52, p["title"], "#fff6fb", p["color"], 6)
    body += text(36, 397, 28, "#f4ebff", p["text"]) + text(36, 434, 27, p["color"], p["result"])
    return svg(680, 460, p["title"], grad("sky", SKIES[art]) + grad("fade", "#110b36/0 #110b36/.93 #110b36 #110b36"), body)

# ---------------------------------------------------------------- the train

def train():
    rng = random.Random(5)
    far = skyline(rng, 1200, 236, 30, 120, "url(#far)")
    s = ['<rect width="1200" height="300" fill="url(#sky)"/>', stars(rng, 60, 1200, 120), '<circle cx="1010" cy="96" r="150" fill="url(#halo)"/><circle cx="1010" cy="96" r="40" fill="#ffe9c8"/>',
         f'<g class="go"><g>{far}</g><g transform="translate(1200)">{far}</g></g>',
         '<rect y="236" width="1200" height="64" fill="url(#water)"/><rect y="230" width="1200" height="11" fill="#1a1240"/>',
         '<path d="' + "".join(f"M{x} 241h26v60h-26Z" for x in range(30, 1200, 146)) + '" fill="#1a1240"/>']
    for i, (label, tools) in enumerate(CFG["train"]):
        x = 26 + i * 386
        nose = i == len(CFG["train"]) - 1
        d = f"M{x + 14} 34H{x + (300 if nose else 362)}" + (f"Q{x + 356} 40 {x + 374} 150V206Q{x + 374} 222 {x + 358} 222" if nose else f"q14 0 14 14V208q0 14-14 14") + f"H{x + 14}q-14 0-14-14V48q0-14 14-14Z"
        s.append(f'<path d="{d}" fill="url(#body)"/><path d="M{x + 1} 196H{x + 374}" stroke="#ff7fb0" stroke-width="5"/>')
        if not nose: s.append(f'<rect x="{x + 376}" y="150" width="10" height="50" fill="#120c34"/>')
        s.append(text(x + 18, 63, 23, "#ffd3e6", label))
        for k, tool in enumerate(tools):
            w = 160 if not nose else 156
            wx, wy = x + 16 + (k % 2) * (w + 10), 76 + (k // 2) * 56
            s.append(f'<rect x="{wx - 5}" y="{wy - 5}" width="{w + 10}" height="58" rx="13" fill="#ffcf8a" opacity=".22"/><rect x="{wx}" y="{wy}" width="{w}" height="48" rx="9" fill="url(#win)"/>'
                     + text(wx + w / 2, wy + 33, 26, "#43206b", tool, extra=' text-anchor="middle"')
                     + f'<rect class="rip" x="{wx + 8}" y="{252 + (k // 2) * 14}" width="{w - 16}" height="4" rx="2" fill="#ffcf8a" opacity=".55"/>')
        s.append("".join(f'<circle cx="{x + c}" cy="224" r="10" fill="#0e0929"/><circle cx="{x + c}" cy="224" r="4" fill="#8d78cc"/>' for c in (46, 78, 296, 328)))
    s.append('<path d="M1166 190L1200 178V224L1166 204Z" fill="#ffe9b0" opacity=".5"/><circle cx="1164" cy="196" r="6" fill="#fff6d8"/>')
    defs = (grad("sky", "#140f45 #54287f #d6608f #ffab84") + grad("far", "#4a2878 #7a3a88") + grad("water", "#9a4688 #2a1a5c") + grad("body", "#6a45b4 #35226f")
            + grad("win", "#fff3cc #ffcf8a") + grad("halo", "#ffcfa0/.6 #ffb48a/.15 none", "radial"))
    label = "Tools. " + ". ".join(f"{a}: {', '.join(b)}" for a, b in CFG["train"])
    return svg(1200, 300, label, defs, "".join(s))

def main():
    days = (json.loads(Path(sys.argv[sys.argv.index("--data") + 1]).read_text())
            if "--data" in sys.argv else fetch(CFG["user"]))
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    art = {"city-night": city(days, NIGHT, True), "city-day": city(days, DAWN, False), "train": train()}
    art.update({p["art"]: poster(p) for p in CFG["posters"]})
    for name, s in art.items():
        (OUT / f"{name}.svg").write_text(s, encoding="utf-8")
    print(f"Drew {len(days)} days, {sum(days.values())} contributions")

if __name__ == "__main__":
    main()
