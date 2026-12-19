#!/usr/bin/env python3
"""profile-alive generator for Prithviraj752.

Makes ONE svg (profile-alive.svg) with: header, /about, links, /featured-work,
/tools, /year-in-code (rainbow 3D city + stat tiles + top languages) and a
/fish-tank where the fish eats only your empty days.

  Live (GitHub Action):   GH_TOKEN=... python gen.py
  Local sample preview:   python gen.py --demo --preview
Standard library only. Nothing is pushed anywhere.

Edit the CONFIG block below to change your text, links and tools.
"""
import argparse
import colorsys
import datetime as dt
import html
import json
import math
import os
import urllib.request

# ----------------------------- CONFIG ---------------------------------
USER = "Prithviraj752"
TAGLINE = "Computer Engineering student  |  learning in public"
ABOUT = [
    "I'm a computer engineering student building my skills one commit at a time.",
    "I'm learning Java, data structures and algorithms, and cloud computing.",
    "I like small projects that teach me something real and ship them on GitHub.",
]
NOW = "Right now: learning Java and practising DSA"
LINKS = [  # (label, small text, url shown only as text; SVG links aren't clickable in READMEs)
    ("GitHub", "@" + USER),
]
TOOLS = [("Java", "Jv", "#f89820"), ("HTML5", "H5", "#e34f26"), ("C", "C", "#5c8dbc"),
         ("C++", "C+", "#00a0dc"), ("Python", "Py", "#ffd43b"), ("JavaScript", "JS", "#f7df1e"),
         ("TypeScript", "TS", "#3178c6"), ("MySQL", "My", "#4aa3c8"), ("MongoDB", "Mg", "#47a248"),
         ("PostgreSQL", "Pg", "#6c9fd1"), ("Git", "Gt", "#f05032"), ("GitHub", "GH", "#c9d1d9")]
# ----------------------------------------------------------------------

W = 900
T = 60  # seconds for one full trip (fish eats day by day)

DEMO_COUNTS = {
    "2026-10-04": 1, "2026-10-07": 3, "2026-10-08": 2, "2026-10-12": 1,
    "2026-10-15": 2, "2026-10-21": 1, "2026-10-23": 1, "2026-10-29": 2,
    "2026-11-01": 1, "2026-11-03": 1, "2026-11-09": 2, "2026-11-14": 1,
    "2026-11-20": 2, "2026-12-02": 1, "2026-12-13": 1, "2026-12-18": 4,
}
DEMO_STATS = dict(commits=24, prs=0, stars=0, forks=0, repos=3)
DEMO_REPOS = [
    dict(name="personal-projects", desc="A collection of personal projects showing my programming and problem solving.", lang="C", color="#5c8dbc", stars=0),
    dict(name="github-intellij-stuff", desc="Notes and files from my IntelliJ and Java learning.", lang="Java", color="#f89820", stars=0),
    dict(name="DSA-practice", desc="(sample) Data structures and algorithms practice.", lang="Java", color="#f89820", stars=0),
    dict(name="cloud-notes", desc="(sample) Cloud computing notes and small labs.", lang="Python", color="#ffd43b", stars=0),
]
DEMO_LANGS = [("C", 52, "#5c8dbc"), ("C++", 20, "#00a0dc"), ("Java", 14, "#f89820"),
              ("Python", 8, "#ffd43b"), ("HTML", 6, "#e34f26")]

QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{totalCommitContributions totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 repositories(privacy:PUBLIC, ownerAffiliations:OWNER, first:100, orderBy:{field:PUSHED_AT,direction:DESC}){
  totalCount nodes{name description stargazerCount forkCount isFork
   primaryLanguage{name color}
   languages(first:6, orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""


def fetch_live(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        headers={"Authorization": "bearer " + token, "Content-Type": "application/json",
                 "User-Agent": "profile-alive"})
    with urllib.request.urlopen(req, timeout=30) as r:
        u = json.load(r)["data"]["user"]
    cc = u["contributionsCollection"]
    counts = {d["date"]: d["contributionCount"]
              for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
    nodes = u["repositories"]["nodes"]
    own = [n for n in nodes if not n["isFork"]]
    stats = dict(commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                 stars=sum(n["stargazerCount"] for n in own),
                 forks=sum(n["forkCount"] for n in own), repos=u["repositories"]["totalCount"])
    feats = sorted(own, key=lambda n: -n["stargazerCount"])[:4]
    repos = [dict(name=n["name"], desc=n["description"] or "No description yet.",
                  lang=(n["primaryLanguage"] or {}).get("name", "n/a"),
                  color=(n["primaryLanguage"] or {}).get("color") or "#8a94c0",
                  stars=n["stargazerCount"]) for n in feats]
    agg = {}
    for n in own:
        for e in n["languages"]["edges"]:
            nm = e["node"]["name"]
            a = agg.setdefault(nm, [0, e["node"]["color"] or "#8a94c0"])
            a[0] += e["size"]
    tot = sum(v[0] for v in agg.values()) or 1
    langs = [(k, v[0] * 100 / tot, v[1]) for k, v in sorted(agg.items(), key=lambda kv: -kv[1][0])][:5]
    return counts, stats, repos, langs, cc["contributionCalendar"]["totalContributions"]


def streaks(counts, today):
    cur = 0
    d = today if counts.get(today.isoformat(), 0) > 0 else today - dt.timedelta(1)
    while counts.get(d.isoformat(), 0) > 0:
        cur += 1
        d -= dt.timedelta(1)
    best = run = 0
    prev = None
    for s in sorted(counts):
        if counts[s] > 0:
            dd = dt.date.fromisoformat(s)
            run = run + 1 if prev and (dd - prev).days == 1 else 1
            best = max(best, run)
            prev = dd
        else:
            run, prev = 0, None
    return cur, best


def shade(hexc, f):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (min(255, int(r * f)), min(255, int(g * f)), min(255, int(b * f)))


def hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, s, v)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


def esc(s, n=None):
    s = s if n is None or len(s) <= n else s[: n - 1] + "..."
    return html.escape(s)


def wrap(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines


def build(counts, stats, repos, langs, today, sample, total_override=None):
    total = total_override if total_override is not None else sum(counts.values())
    cur, best = streaks(counts, today)
    active = sum(1 for v in counts.values() if v > 0)

    start = today - dt.timedelta(364)
    start -= dt.timedelta((start.weekday() + 1) % 7)
    nweeks = ((today - start).days // 7) + 1
    empty_days = sum(1 for w in range(nweeks) for d in range(7)
                     if start + dt.timedelta(w * 7 + d) <= today
                     and counts.get((start + dt.timedelta(w * 7 + d)).isoformat(), 0) == 0)

    o = []
    add = o.append
    add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} HH" width="{W}" '
        f'font-family="Segoe UI, Ubuntu, Helvetica, Arial, sans-serif">')
    add('''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#070a18"/><stop offset="1" stop-color="#12183a"/></linearGradient>
<linearGradient id="panel" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#171d44"/><stop offset="1" stop-color="#0b0f2a"/></linearGradient>
<linearGradient id="hero" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b2150"/><stop offset=".6" stop-color="#14123a"/><stop offset="1" stop-color="#0d3b3a"/></linearGradient>
<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2ee6a8"/><stop offset="1" stop-color="#4aa3ff"/></linearGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0a0f2b"/><stop offset="1" stop-color="#05081c"/></linearGradient>
</defs>''')
    add('<rect width="900" height="HH" fill="url(#bg)"/>')

    def panel(x, y, w, h, fill="panel"):
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="url(#{fill})" stroke="#ffffff1c"/>')

    def tag(x, y, text, right=False):
        add(f'<text x="{x}" y="{y}" font-family="Consolas, Menlo, monospace" font-size="12" '
            f'font-weight="700" fill="#2ee6a8"{" text-anchor=\"end\"" if right else ""}>{html.escape(text)}</text>')

    y = 20
    # ---------------- header ----------------
    panel(30, y, 840, 92, "hero")
    add(f'<text x="58" y="{y + 44}" font-size="30" font-weight="800" fill="url(#accent)">{esc(USER)}</text>')
    add(f'<text x="58" y="{y + 70}" font-size="13" fill="#aab3e0">{esc(TAGLINE)}</text>')
    add(f'<circle cx="744" cy="{y + 36}" r="4" fill="#2ee6a8"><animate attributeName="opacity" values="1;.25;1" dur="2s" repeatCount="indefinite"/></circle>')
    add(f'<text x="846" y="{y + 40}" font-size="12" fill="#aab3e0" text-anchor="end">shipping in public</text>')
    y += 108

    # ---------------- about ----------------
    lines = []
    for p in ABOUT:
        lines += wrap(p, 98)
    ah = 58 + len(lines) * 21 + 30
    panel(30, y, 840, ah, "hero")
    tag(54, y + 28, "~/about")
    add(f'<rect x="54" y="{y + 38}" width="34" height="3" rx="1.5" fill="#c6ff3d"/>')
    for i, ln in enumerate(lines):
        add(f'<text x="54" y="{y + 66 + i * 21}" font-size="14" fill="#dfe4ff">{esc(ln)}</text>')
    add(f'<circle cx="58" cy="{y + ah - 20}" r="3.5" fill="#2ee6a8"/>')
    add(f'<text x="70" y="{y + ah - 15}" font-size="13" font-weight="600" fill="#e8ecff">{esc(NOW)}</text>')
    y += ah + 14

    # ---------------- featured work ----------------
    panel(30, y, 840, 40)
    tag(54, y + 25, "~/featured-work")
    add(f'<text x="846" y="{y + 25}" font-size="12" fill="#8a94c0" text-anchor="end">things I built and use every day</text>')
    y += 54
    cw, chh = 412, 108
    for i, r in enumerate(repos[:4]):
        cx = 30 + (i % 2) * (cw + 16)
        cy = y + (i // 2) * (chh + 14)
        panel(cx, cy, cw, chh)
        add(f'<circle cx="{cx + cw - 54}" cy="{cy + 8}" r="46" fill="{r["color"]}" fill-opacity=".10"/>')
        add(f'<text x="{cx + 22}" y="{cy + 34}" font-size="18" font-weight="700" fill="#e8ecff">{esc(r["name"], 30)}</text>')
        for j, ln in enumerate(wrap(r["desc"], 58)[:2]):
            add(f'<text x="{cx + 22}" y="{cy + 58 + j * 17}" font-size="12" fill="#aab3e0">{esc(ln)}</text>')
        add(f'<circle cx="{cx + 26}" cy="{cy + chh - 18}" r="5" fill="{r["color"]}"/>')
        add(f'<text x="{cx + 38}" y="{cy + chh - 14}" font-size="12" fill="#dfe4ff">{esc(r["lang"])}</text>')
        add(f'<text x="{cx + cw - 22}" y="{cy + chh - 14}" font-family="Consolas, Menlo, monospace" '
            f'font-size="12" font-weight="700" fill="#2ee6a8" text-anchor="end">star {r["stars"]}</text>')
    rows = (min(4, len(repos)) + 1) // 2
    y += rows * (chh + 14)

    # ---------------- tools ----------------
    panel(30, y, 840, 118)
    tag(54, y + 26, "~/tools")
    add(f'<text x="846" y="{y + 26}" font-size="12" fill="#8a94c0" text-anchor="end">what I build with</text>')
    n = len(TOOLS)
    gap = (840 - 60 - n * 46) / max(1, n - 1)
    for i, (name, ab, col) in enumerate(TOOLS):
        tx = 54 + i * (46 + gap)
        add(f'<rect x="{tx:.1f}" y="{y + 44}" width="46" height="46" rx="11" fill="{col}"/>')
        dark = col in ("#ffd43b", "#f7df1e", "#c9d1d9")
        add(f'<text x="{tx + 23:.1f}" y="{y + 73}" font-size="17" font-weight="800" '
            f'fill="{"#101530" if dark else "#fff"}" text-anchor="middle">{esc(ab)}</text>')
        add(f'<text x="{tx + 23:.1f}" y="{y + 108}" font-size="10" fill="#8a94c0" text-anchor="middle">{esc(name)}</text>')
    y += 132

    # ---------------- year in code ----------------
    ph = 335
    panel(30, y, 840, ph, "sky")
    # twinkling stars
    for i in range(26):
        sx = 40 + (i * 193) % 800
        sy = y + 12 + (i * 71) % (ph - 24)
        add(f'<circle cx="{sx}" cy="{sy}" r="1" fill="#fff" opacity=".5"><animate attributeName="opacity" '
            f'values=".15;.8;.15" dur="{3 + i % 4}s" begin="{(i % 5) * .6}s" repeatCount="indefinite"/></circle>')
    tag(54, y + 26, "~/year-in-code")
    add(f'<text x="54" y="{y + 62}" font-size="34" font-weight="800" fill="#fff">{total:,}</text>')
    add(f'<text x="54" y="{y + 82}" font-size="12" fill="#aab3e0">contributions in the last 12 months  |  {active} active days</text>')

    AX, AY, BX, BY = 9.0, 2.3, -4.4, 7.2
    ox = 60 + 6 * 4.4
    oy = y + 150

    def origin(w, d):
        return ox + w * AX + d * BX, oy + w * AY + d * BY

    mx = max(list(counts.values()) + [1])
    cells = []
    for w in range(nweeks):
        for d in range(7):
            day = start + dt.timedelta(w * 7 + d)
            if day <= today:
                cells.append((w, d, counts.get(day.isoformat(), 0)))
    cells.sort(key=lambda c: c[0] * AY + c[1] * BY)
    k = 0.88
    for w, d, c in cells:
        px, py = origin(w, d)
        P = [(px, py), (px + AX * k, py + AY * k),
             (px + (AX + BX) * k, py + (AY + BY) * k), (px + BX * k, py + BY * k)]
        if c == 0:
            add('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in P) + '" fill="#ffffff" fill-opacity=".05"/>')
            continue
        top = hsv(0.22 + 0.62 * (w / max(1, nweeks - 1)), 0.85, 0.98)
        h = 10 + 62 * (min(c, mx) / mx) ** 0.7
        L = [P[3], P[2], (P[2][0], P[2][1] - h), (P[3][0], P[3][1] - h)]
        R = [P[1], P[2], (P[2][0], P[2][1] - h), (P[1][0], P[1][1] - h)]
        Tp = [(a, b - h) for a, b in P]
        for poly, col in ((L, shade(top, .62)), (R, shade(top, .42)), (Tp, top)):
            add('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in poly) + f'" fill="{col}"/>')

    # stat tiles
    tiles = [("commits", str(stats["commits"]), "12 months"), ("pull requests", str(stats["prs"]), "12 months"),
             ("stars earned", str(stats["stars"]), "all repos"), ("forks", str(stats["forks"]), "all repos"),
             ("public repos", str(stats["repos"]), "owned"), ("best streak", str(best), "days in a row")]
    for i, (lab, val, sub) in enumerate(tiles):
        tx = 600 + (i % 2) * 130
        ty = y + 46 + (i // 2) * 60
        add(f'<rect x="{tx}" y="{ty}" width="122" height="52" rx="9" fill="#ffffff" fill-opacity=".05" stroke="#ffffff1c"/>')
        add(f'<text x="{tx + 10}" y="{ty + 15}" font-size="9.5" fill="#8a94c0">{lab}</text>')
        add(f'<text x="{tx + 10}" y="{ty + 38}" font-size="22" font-weight="800" fill="#2ee6a8">{val}</text>')
        add(f'<text x="{tx + 112}" y="{ty + 46}" font-size="8" fill="#6c76a3" text-anchor="end">{sub}</text>')

    # donut
    dcx, dcy, dr = 630, y + 272, 30
    add(f'<text x="600" y="{y + 232}" font-size="11" font-weight="700" fill="#dfe4ff">Top languages</text>')
    circ = 2 * math.pi * dr
    off = 0.0
    tl = sum(p for _, p, _ in langs) or 1
    for name, pct, col in langs:
        seg = circ * pct / tl
        add(f'<circle cx="{dcx}" cy="{dcy}" r="{dr}" fill="none" stroke="{col}" stroke-width="12" '
            f'stroke-dasharray="{seg:.2f} {circ - seg:.2f}" stroke-dashoffset="{-off:.2f}" '
            f'transform="rotate(-90 {dcx} {dcy})"/>')
        off += seg
    add(f'<text x="{dcx}" y="{dcy + 5}" font-size="14" font-weight="800" fill="#fff" text-anchor="middle">{len(langs)}</text>')
    for i, (name, pct, col) in enumerate(langs):
        ly = y + 252 + i * 15
        add(f'<circle cx="684" cy="{ly - 3}" r="3.5" fill="{col}"/>')
        add(f'<text x="694" y="{ly}" font-size="10.5" fill="#dfe4ff">{esc(name, 14)}</text>')
        add(f'<text x="850" y="{ly}" font-size="10.5" fill="#8a94c0" text-anchor="end">{pct * 100 / tl:.1f}%</text>')

    note = "  |  sample data (local preview)" if sample else ""
    add(f'<text x="54" y="{y + ph - 14}" font-size="9.5" fill="#6c76a3">taller = more contributions  |  updated {today.isoformat()}{note}</text>')
    y += ph + 14

    # ---------------- fish tank (terminal window) ----------------
    th_ = 215
    add(f'<rect x="30" y="{y}" width="840" height="{th_}" rx="16" fill="#0a0d1f" stroke="#ffffff26"/>')
    add(f'<rect x="30" y="{y}" width="840" height="34" rx="16" fill="#151a38"/>')
    add(f'<rect x="30" y="{y + 18}" width="840" height="16" fill="#151a38"/>')
    for i, c_ in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        add(f'<circle cx="{54 + i * 20}" cy="{y + 17}" r="6" fill="{c_}"/>')
    add(f'<text x="450" y="{y + 22}" font-family="Consolas, Menlo, monospace" font-size="12" fill="#8a94c0" text-anchor="middle">fish-tank</text>')
    tag(54, y + 62, "~/fish-tank")
    add(f'<text x="846" y="{y + 62}" font-family="Consolas, Menlo, monospace" font-size="11" fill="#8a94c0" text-anchor="end">the fish only eats empty days. the commits stay.</text>')
    pitch, size = 15.0, 11.0
    gx0, gy0 = 57, y + 78
    levels = ["#2f5d12", "#4f8f14", "#86c81a", "#c9f53d"]
    add('<defs><linearGradient id="fishg" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#ffb347"/><stop offset="1" stop-color="#ff6a1a"/></linearGradient></defs>')
    order = []
    for w in range(nweeks):
        for d in (range(7) if w % 2 == 0 else range(6, -1, -1)):
            if start + dt.timedelta(w * 7 + d) <= today:
                order.append((w, d))
    idx = {wd: i for i, wd in enumerate(order)}
    N = len(order)
    fish_pts = [f"{gx0 + w * pitch + size / 2:.1f},{gy0 + d * pitch + size / 2:.1f}" for w, d in order]
    for w in range(nweeks):
        for d in range(7):
            day = start + dt.timedelta(w * 7 + d)
            if day > today:
                continue
            c = counts.get(day.isoformat(), 0)
            gx, gy = gx0 + w * pitch, gy0 + d * pitch
            add(f'<rect x="{gx:.1f}" y="{gy:.1f}" width="{size}" height="{size}" rx="2.5" fill="#141b3d"/>')
            if c > 0:
                lvl = min(3, max(0, math.ceil(c / mx * 4) - 1))
                add(f'<rect x="{gx:.1f}" y="{gy:.1f}" width="{size}" height="{size}" rx="2.5" fill="{levels[lvl]}"/>')
            else:
                t = max(0.001, idx[(w, d)] / max(1, N - 1))
                add(f'<circle cx="{gx + size / 2:.1f}" cy="{gy + size / 2:.1f}" r="1.7" fill="#cfe9ff">'
                    f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;{t:.4f};{min(1, t + .0015):.4f};1" '
                    f'dur="{T}s" repeatCount="indefinite"/></circle>')
    add('<g><g transform="scale(1.7)">'
        '<polygon points="-10,0 -21,-9 -19,0 -21,9" fill="#ff7a1a">'
        '<animateTransform attributeName="transform" type="rotate" values="-12 -10 0;12 -10 0;-12 -10 0" dur="0.55s" repeatCount="indefinite"/></polygon>'
        '<ellipse cx="0" cy="0" rx="12" ry="8" fill="url(#fishg)"/>'
        '<path d="M-4,-7 Q0,-14 6,-6.5" fill="#ff7a1a"/>'
        '<path d="M-6,-5 Q-4,0 -6,5" stroke="#ffe2b8" stroke-width="1" fill="none" opacity=".8"/>'
        '<path d="M-1,2 Q3,7 7,3" fill="#ff7a1a" opacity=".8"/>'
        '<circle cx="6.5" cy="-1.8" r="2.6" fill="#fff"/><circle cx="7.2" cy="-1.8" r="1.4" fill="#101530"/>'
        '<circle cx="15" cy="-5" r="1.5" fill="none" stroke="#9ad7ff" stroke-width=".7">'
        '<animate attributeName="cy" values="-3;-13" dur="1.3s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values=".9;0" dur="1.3s" repeatCount="indefinite"/></circle></g>'
        f'<animateMotion dur="{T}s" repeatCount="indefinite" calcMode="linear" values="{";".join(fish_pts)}"/></g>')
    add(f'<text x="54" y="{y + th_ - 16}" font-family="Consolas, Menlo, monospace" font-size="10.5" fill="#8a94c0">{active} active days  .  '
        f'{total:,} contributions  .  {empty_days} empty days of fish food</text>')
    add(f'<text x="846" y="{y + th_ - 16}" font-family="Consolas, Menlo, monospace" font-size="10.5" fill="#6c76a3" text-anchor="end">refilled daily</text>')
    y += th_ + 20

    add("</svg>")
    return "\n".join(o).replace("HH", str(y))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--user", default=USER)
    ap.add_argument("--out", default="profile-alive.svg")
    ap.add_argument("--today")
    a = ap.parse_args()

    if a.demo:
        today = dt.date.fromisoformat(a.today or "2026-12-19")
        counts, stats, repos, langs = DEMO_COUNTS, DEMO_STATS, DEMO_REPOS, DEMO_LANGS
        live_total = None
    else:
        tok = os.environ.get("GH_PAT") or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not tok:
            raise SystemExit("Set GH_TOKEN (or use --demo for a local preview).")
        today = dt.date.fromisoformat(a.today) if a.today else dt.datetime.utcnow().date()
        counts, stats, repos, langs, live_total = fetch_live(a.user, tok)
        if not langs:
            langs = [("n/a", 100, "#8a94c0")]

    svg = build(counts, stats, repos, langs, today, a.demo, live_total)
    open(a.out, "w", encoding="utf-8").write(svg)
    print("wrote", a.out)
    if a.preview:
        page = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                "<title>Profile preview</title><body style='margin:0;background:#0d1117;display:flex;"
                "justify-content:center;padding:12px'><div style='max-width:900px;width:100%'>"
                + svg.replace('width="900"', 'width="100%"', 1) + "</div></body>")
        open("preview.html", "w", encoding="utf-8").write(page)
        print("wrote preview.html")


if __name__ == "__main__":
    main()
