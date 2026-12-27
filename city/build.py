"""Draws the profile city from a year of GitHub contributions.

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

THEMES = {
    "night": dict(
        sky=["#060a1c", "#141a44", "#43265f", "#a8456f"], ground="#080c20", ink="#f6f1ff", soft="#c3c4e6",
        quiet=("#343c74", "#1d2350", "#141938"), lit=("#5fe9ff", "#4a349a", "#2f2170"),
        window="#ffd071", window_off="#1b1450", edge="#5fe9ff", road="#11163a", lane="#5a62a0",
        orb="#ffe9c4", accent=["#ffd071", "#5fe9ff", "#ff7fa8", "#9df0a5"], panel="#0d1230", track="#262d5c",
        frame="#4d5590", head="#fff1c9", tail="#ff5f7a"),
    "day": dict(
        sky=["#8fcdf0", "#bfe4f5", "#e6f3ee", "#ffe6c4"], ground="#c9d3df", ink="#141c46", soft="#38426f",
        quiet=("#ffffff", "#d3dbe9", "#b4c0d6"), lit=("#ff9a62", "#ee6349", "#c74637"),
        window="#fff0bd", window_off="#a93a30", edge="#a5352b", road="#8f9cb5", lane="#f4f6fa",
        orb="#fff6d8", accent=["#b45309", "#0b6f92", "#b42357", "#23713a"], panel="#ffffff", track="#e3e8f1",
        frame="#7c88a6", head="#ffffff", tail="#d63a3a"),
}

# ---------------------------------------------------------------- data

def fetch(user):
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
           weeks{contributionDays{date contributionCount}}}}}}"""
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

# ---------------------------------------------------------------- drawing

W, H = 1200, 680
OX, OY = 58, 520                     # back-left corner of the city
WX, WY, DX, DY = 18.2, -4.3, 13, 9   # screen step for one week, one weekday

def pt(w, d, z=0):
    return OX + w * WX + d * DX, OY + w * WY + d * DY - z

def poly(points, fill, extra=""):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}Z" fill="{fill}"{extra}/>'

def fonts():
    css = ""
    for name in ("display", "text"):
        b = base64.b64encode((HERE / "fonts" / f"{name}.woff2").read_bytes()).decode()
        css += f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{b})}}"
    return css + (".d{font-family:display,'Arial Narrow',sans-serif}"
                  ".t{font-family:text,'Segoe UI',Helvetica,Arial,sans-serif}")

def windows(w, d, z, rng, on, off):
    """Window quads on both visible walls, split between three twinkle groups."""
    a, b = .1, .9
    for wall in ("front", "side"):
        cols = 3 if wall == "front" else 2
        for r in range(int((z - 12) // 11)):
            lo = 7 + r * 11
            for c in range(cols):
                s0 = a + (b - a) * (c + .18) / cols; s1 = a + (b - a) * (c + .82) / cols
                f = (lambda s, h: pt(w + s, d + b, h)) if wall == "front" else (lambda s, h: pt(w + a, d + s, h))
                q = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in (f(s0, lo), f(s1, lo), f(s1, lo + 6), f(s0, lo + 6))) + "Z"
                (off if rng.random() < .2 else on[rng.randrange(3)]).append(q)

def building(w, d, z, colors, edge=None):
    a, b = .1, .9
    top, front, side = colors
    s = poly([pt(w+a, d+a), pt(w+a, d+b), pt(w+a, d+b, z), pt(w+a, d+a, z)], side)
    s += poly([pt(w+a, d+b), pt(w+b, d+b), pt(w+b, d+b, z), pt(w+a, d+b, z)], front)
    s += poly([pt(w+a, d+a, z), pt(w+b, d+a, z), pt(w+b, d+b, z), pt(w+a, d+b, z)], top,
              f' stroke="{edge}" stroke-width="1.5" stroke-linejoin="round"' if edge else "")
    return s

def nice(d):
    return f"{d.day} {d:%b}"

def city(days, theme):
    t, night, cells = THEMES[theme], theme == "night", grid(days)
    rng = random.Random(7)
    weeks = max(c[0] for c in cells) + 1
    total, active = sum(c[3] for c in cells), sum(1 for c in cells if c[3])
    peak = max(cells, key=lambda c: c[3])
    top = max(peak[3], 1)
    s = []

    if night:
        for _ in range(95):
            x, y, r = rng.uniform(0, W), rng.uniform(0, 330) ** .97, rng.choice((.8, 1, 1.5))
            if 40 < x < 660 and y < 225: continue   # keep the sky clear behind the name
            s.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#fff" opacity="{rng.uniform(.25,.85):.2f}"/>')
        s.append(f'<circle cx="905" cy="128" r="150" fill="url(#halo)"/><circle cx="905" cy="128" r="50" fill="{t["orb"]}"/>'
                 '<g fill="#e3c79b" opacity=".55"><circle cx="889" cy="114" r="10"/><circle cx="921" cy="140" r="7"/><circle cx="913" cy="104" r="4"/></g>')
    else:
        s.append(f'<circle cx="905" cy="128" r="160" fill="url(#halo)"/><circle cx="905" cy="128" r="46" fill="{t["orb"]}"/>')
        for x, y, k in ((742, 92, 1), (1040, 178, 1.25), (640, 282, .8)):
            s.append(f'<path transform="translate({x} {y}) scale({k})" d="M0 24a16 16 0 0 1 6-31 26 26 0 0 1 49-7 19 19 0 0 1 29 15 12 12 0 0 1 0 23Z" fill="#fff" opacity=".85"/>')

    # far skyline: scenery only, so it stays flat and faint
    x, path = -10, f"M-10 {H}"
    while x < W + 20:
        bw, y = rng.randint(22, 58), 452 - x * .16 - rng.randint(0, 74)
        path += f"V{y:.0f}h{bw}"; x += bw
    s.append(f'<path d="{path}V{H}Z" fill="{t["sky"][1] if night else "#a9c6dc"}" opacity="{.62 if night else .5}"/>')

    # ground and the road along the front
    s.append(poly([(0, OY + 26), (W, pt((W - OX) / WX, 0)[1] - 8), (W, H), (0, H)], t["ground"]))
    s.append(poly([pt(-.6, -.6), pt(weeks + .6, -.6), pt(weeks + .6, 7.5), pt(-.6, 7.5)], t["road"]))
    r0, r1 = pt(-14, 8.6), pt(weeks + 9, 8.6)
    s.append(f'<path d="M{r0[0]:.0f} {r0[1]:.0f}L{r1[0]:.0f} {r1[1]:.0f}" stroke="{t["road"]}" stroke-width="19"/>'
             f'<path d="M{r0[0]:.0f} {r0[1]:.0f}L{r1[0]:.0f} {r1[1]:.0f}" stroke="{t["lane"]}" stroke-width="1.5" stroke-dasharray="12 12"/>')

    # one block per day, drawn back to front
    for w, d, date, n in sorted(cells, key=lambda c: (-c[0], c[1])):
        if not n:
            s.append(building(w, d, 5 + rng.random() ** 2 * 20, t["quiet"]))
            continue
        z = 46 + 150 * math.sqrt(n / top)
        on, off = ([], [], []), []
        windows(w, d, z, rng, on, off)
        s.append(f'<g><title>{n} on {nice(date)}</title>' + building(w, d, z, t["lit"], t["edge"])
                 + f'<path d="{"".join(off)}" fill="{t["window_off"]}"/>'
                 + "".join(f'<path class="w{i}" d="{"".join(p)}" fill="{t["window"]}"/>' for i, p in enumerate(on) if p) + "</g>")

    # traffic
    for i, (lane, dur, delay) in enumerate(((8.25, 19, 0), (8.25, 19, -8), (8.95, 23, -4), (8.95, 23, -15))):
        a, b = pt(-7, lane), pt(weeks + 7, lane)
        if i > 1: a, b = b, a
        s.append(f'<g class="car"><path d="M-6 {1.4 if i < 2 else -1.4}L6 {-1.4 if i < 2 else 1.4}" stroke="{t["head"] if i < 2 else t["tail"]}" stroke-width="4" stroke-linecap="round"/>'
                 f'<animateMotion dur="{dur}s" begin="{delay}s" repeatCount="indefinite" path="M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}"/></g>')

    # months along the kerb
    seen = None
    for w, d, date, n in cells:
        if d == 0 and date.month != seen:
            if seen is not None:
                x, y = pt(w, 10.9)
                s.append(f'<text class="t" x="{x:.0f}" y="{y:.0f}" font-size="18" fill="{t["soft"]}" transform="rotate(-13.3 {x:.0f} {y:.0f})">{date:%b}</text>')
            seen = date.month

    # flag on the busiest day
    if peak[3]:
        z = 46 + 150
        x, y = pt(peak[0] + .5, peak[1] + .5, z)
        end = x > W - 300
        anchor = ' text-anchor="end"' if end else ""
        s.append(f'<path d="M{x:.1f} {y:.1f}V{y-34:.1f}" stroke="{t["ink"]}" stroke-width="2"/>'
                 f'<circle class="beacon" cx="{x:.1f}" cy="{y-36:.1f}" r="4.5" fill="{t["tail"]}"/>'
                 f'<text class="t" x="{x + (-12 if end else 12):.0f}" y="{y-29:.0f}" font-size="21" fill="{t["ink"]}"'
                 f'{anchor}>Busiest day: {peak[3]} on {nice(peak[2])}</text>')

    s.append(f'<text class="d" x="56" y="122" font-size="98" fill="{t["ink"]}">{escape(CFG["name"])}</text>')
    for i, line in enumerate(CFG["tagline"]):
        s.append(f'<text class="t" x="58" y="{168 + i*36}" font-size="29" fill="{t["ink"]}">{escape(line)}</text>')

    s.append(f'<text class="t" x="1150" y="614" font-size="27" text-anchor="end" fill="{t["ink"]}">'
             f'{total:,} contribution{"s" * (total != 1)} on {active} day{"s" * (active != 1)}</text>'
             f'<text class="t" x="1150" y="645" font-size="20" text-anchor="end" fill="{t["soft"]}">Every block is a day. The lights are on where I contributed.</text>')

    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip((0, .3, .55, .78), t["sky"]))
    label = f'{CFG["name"]}. A city of the past year: {total} contributions on {active} days.'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">'
            f'<style>{fonts()}'
            '@keyframes tw{0%,72%,100%{opacity:1}80%,90%{opacity:.25}}@keyframes bl{50%{opacity:.15}}'
            '.w0{animation:tw 7s infinite}.w1{animation:tw 9s -3s infinite}.w2{animation:tw 11s -6s infinite}.beacon{animation:bl 2s infinite}'
            '@media(prefers-reduced-motion:reduce){.w0,.w1,.w2,.beacon{animation:none}.car{display:none}}</style>'
            f'<defs><linearGradient id="sky" x2="0" y2="1">{stops}</linearGradient>'
            f'<radialGradient id="halo"><stop offset="0" stop-color="{t["orb"]}" stop-opacity=".42"/><stop offset=".45" stop-color="{t["orb"]}" stop-opacity=".16"/><stop offset=".75" stop-color="{t["orb"]}" stop-opacity=".04"/><stop offset="1" stop-color="{t["orb"]}" stop-opacity="0"/></radialGradient>'
            f'<clipPath id="r"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>'
            f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="url(#sky)"/>{"".join(s)}</g></svg>')

def board(p, theme):
    """A rooftop billboard for one project."""
    t = THEMES[theme]; c = t["accent"][p["accent"]]; night = theme == "night"
    s = [f'<g stroke="{t["frame"]}" stroke-width="5" fill="none"><path d="M110 330V396M570 330V396M110 396L190 330M570 396L490 330M340 330V396"/></g>'
         f'<path d="M40 397H640" stroke="{t["frame"]}" stroke-width="7" stroke-linecap="round"/>']
    if night:
        s.append(f'<rect x="12" y="12" width="656" height="318" rx="10" fill="none" stroke="{c}" stroke-width="13" opacity=".2"/>')
    s.append(f'<rect x="12" y="12" width="656" height="318" rx="10" fill="{t["panel"]}" stroke="{c}" stroke-width="4"/>')
    s.append(f'<text class="d" x="40" y="74" font-size="46" fill="{c}">{escape(p["title"])}</text>')
    for i, line in enumerate(p["text"]):
        s.append(f'<text class="t" x="40" y="{114 + i*33}" font-size="27" fill="{t["ink"]}">{escape(line)}</text>')
    ch = p["chart"]
    if ch["type"] == "bars":
        s.append(f'<text class="t" x="40" y="200" font-size="22" fill="{t["soft"]}">{escape(ch["label"])}</text>')
        for i, (name, v, shown) in enumerate(ch["rows"]):
            y = 218 + i * 50
            s.append(f'<rect x="290" y="{y}" width="260" height="30" rx="3" fill="{t["track"]}"/>'
                     f'<rect x="290" y="{y}" width="{260 * v / ch["max"]:.1f}" height="30" rx="3" fill="{c}"/>'
                     f'<text class="t" x="40" y="{y+23}" font-size="24" fill="{t["ink"]}">{escape(name)}</text>'
                     f'<text class="t" x="566" y="{y+24}" font-size="26" fill="{t["ink"]}">{escape(shown)}</text>')
    else:
        s.append(f'<clipPath id="g"><circle cx="340" cy="244" r="42"/></clipPath>'
                 f'<g fill="none" stroke="{t["frame"]}" stroke-width="2"><ellipse cx="340" cy="244" rx="150" ry="34"/><ellipse cx="340" cy="244" rx="272" ry="66"/></g>'
                 f'<circle cx="340" cy="244" r="42" fill="{c}"/>'
                 f'<g clip-path="url(#g)" fill="{t["accent"][3]}"><path d="M302 214q22-14 36 2t-8 22-20 16-16-14ZM352 246q20-12 32 2t-10 30-22-8ZM340 200q20-4 26 8t-18 8Z"/></g>'
                 # the front half of the inner orbit passes over the planet
                 f'<path d="M190 244A150 34 0 0 0 490 244" fill="none" stroke="{t["frame"]}" stroke-width="2"/>'
                 f'<circle r="8" fill="{t["ink"]}" class="still" cx="224" cy="266"/>'
                 f'<g class="move"><circle r="8" fill="{t["ink"]}"><animateMotion dur="14s" repeatCount="indefinite" path="M612 244A272 66 0 1 1 68 244A272 66 0 1 1 612 244"/></circle></g>'
                 f'<circle r="6" fill="{t["accent"][0]}" cx="522" cy="196"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 402" role="img" aria-label="{escape(p["title"])}">'
            f'<style>{fonts()}.still{{display:none}}@media(prefers-reduced-motion:reduce){{.move{{display:none}}.still{{display:inline}}}}</style>{"".join(s)}</svg>')

def main():
    days = (json.loads(Path(sys.argv[sys.argv.index("--data") + 1]).read_text())
            if "--data" in sys.argv else fetch(CFG["user"]))
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        (OUT / f"city-{theme}.svg").write_text(city(days, theme), encoding="utf-8")
        for p in CFG["projects"]:
            (OUT / f'{p["file"]}-{theme}.svg').write_text(board(p, theme), encoding="utf-8")
    print(f"Drew {len(days)} days, {sum(days.values())} contributions")

if __name__ == "__main__":
    main()
