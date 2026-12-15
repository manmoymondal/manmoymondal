#!/usr/bin/env python3
"""Generates images/desktop.svg for the profile README (live clock, stats, ASCII avatar)."""
import io, os, json, random, urllib.request
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape as esc

# ---------- EDIT ME ----------
USER = "manmoymondal"
TZ = "Asia/Kolkata"
ROLE = "Backend developer"
LOCATION = "West Bengal, IN · onchain"
FOCUS = "Rust, systems, bots"
LANGS = "Rust, TypeScript, Python, C++"
FRONTEND = "React, HTML, CSS"
TOOLS = "Linux, Git, Cloudflare"
BUILDING = "TgFileToLinkBot"
EXPLORING = "system design"
CONTACT = [  # rows with an empty value are skipped
    ("GitHub", f"github.com/{USER}"),
    ("Email", "monmoymondal46@gmail.com"),
    ("X", ""),         # e.g. "@yourhandle"
    ("LinkedIn", ""),  # e.g. "in/yourname"
]
TRACK = "lofi hip hop radio"
OUT = "images/desktop.svg"
# -----------------------------

def stats():
    tok = os.environ.get("GITHUB_TOKEN")
    if not tok: return 961, 114
    q = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    try:
        req = urllib.request.Request("https://api.github.com/graphql",
            json.dumps({"query": q, "variables": {"l": USER}}).encode(),
            {"Authorization": f"bearer {tok}", "Content-Type": "application/json"})
        cal = json.load(urllib.request.urlopen(req, timeout=20))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
        cur = date.today()
        if days.get(cur.isoformat(), 0) == 0: cur -= timedelta(days=1)  # today may still be empty
        streak = 0
        while days.get(cur.isoformat(), 0) > 0: streak += 1; cur -= timedelta(days=1)
        return cal["totalContributions"], streak
    except Exception as e:
        print("stats fallback:", e); return 961, 114

def ascii_art(cols=50, rows=27):
    from PIL import Image, ImageOps, ImageFilter
    try:
        raw = urllib.request.urlopen(f"https://github.com/{USER}.png?size=400", timeout=20).read()
        im = Image.open(io.BytesIO(raw)).convert("L")
    except Exception as e:
        print("avatar fallback:", e)
        im = Image.radial_gradient("L").resize((400, 400)); im = ImageOps.invert(im)
    im = ImageOps.autocontrast(im, cutoff=2).filter(ImageFilter.UnsharpMask(2, 120, 3))
    im = im.resize((cols, rows), Image.LANCZOS)
    ramp = " .:-=+*#%@"
    lines = []
    for y in range(rows):
        lines.append("".join(ramp[min(9, int((im.getpixel((x, y)) / 255) ** 1.15 * 9.99))] for x in range(cols)).rstrip())
    return lines

def build():
    now = datetime.now(ZoneInfo(TZ))
    clock = now.strftime("%a %d %b · %H:%M")
    contribs, streak = stats()
    art = ascii_art()
    W, H = 1000, 650
    rnd = random.Random(7)

    stars = "".join(
        f'<circle class="st" cx="{rnd.randint(8,W-8)}" cy="{rnd.randint(8,380)}" r="{rnd.choice([.6,.9,1.2])}" '
        f'fill="#fff" style="animation-delay:{rnd.random()*5:.1f}s"/>' for _ in range(45))

    # ASCII window
    ax, ay = 24, 76
    art_txt = "".join(
        f'<text x="{ax+24}" y="{ay+92+i*11.2:.1f}" xml:space="preserve" fill="url(#ag)" font-size="10">{esc(l)}</text>'
        for i, l in enumerate(art))

    # fastfetch rows
    rx = 404
    rows, y = [], 150
    def kv(k, v, col="#fdba74"):
        nonlocal y
        rows.append(f'<text x="{rx+28}" y="{y}" fill="{col}">{k}</text>'
                    f'<text x="{rx+150}" y="{y}" fill="#6b4f7d">···</text>'
                    f'<text x="{rx+190}" y="{y}" fill="#f3e8ff">{esc(v)}</text>')
        y += 21
    def head(t):
        nonlocal y
        y += 5
        rows.append(f'<text x="{rx+28}" y="{y}" fill="#f9a8d4">—  {t}</text>'
                    f'<line x1="{rx+28+len(t)*8+34}" x2="{rx+544}" y1="{y-4}" y2="{y-4}" stroke="#ffffff" stroke-opacity=".14"/>')
        y += 22
    rows.append(f'<text x="{rx+28}" y="{y-8}" fill="#f9a8d4" font-weight="700" font-size="14">{USER}<tspan fill="#c4b5fd">@</tspan>github</text>'
                f'<line x1="{rx+28}" x2="{rx+544}" y1="{y}" y2="{y}" stroke="#ffffff" stroke-opacity=".18"/>')
    y += 24
    kv("Role", ROLE); kv("Location", LOCATION); kv("Focus", FOCUS); y += 8
    kv("Languages", LANGS, "#c4b5fd"); kv("Frontend", FRONTEND, "#c4b5fd"); kv("Tools", TOOLS, "#c4b5fd"); y += 8
    kv("Building", BUILDING, "#f9a8d4"); kv("Exploring", EXPLORING, "#f9a8d4")
    head("Contact")
    for k, v in CONTACT:
        if v: kv(k, v)
    head("GitHub Stats")
    kv("Contributions", f"{contribs:,}  (last year)"); kv("Streak", f"{streak} days")
    pal = ["#f87171", "#fdba74", "#fde68a", "#86efac", "#67e8f9", "#a5b4fc", "#c4b5fd", "#f9a8d4"]
    sw = "".join(f'<rect x="{rx+28+i*26}" y="{y+2}" width="20" height="12" rx="3" fill="{c}"/>' for i, c in enumerate(pal))

    # equalizer
    bars = ""
    for i in range(46):
        h = rnd.randint(8, 30)
        c = ["#f9a8d4", "#fdba74", "#c4b5fd"][i % 3]
        bars += (f'<rect class="eq" x="{300+i*14}" y="{H-92+ (36-h)/2:.1f}" width="5" height="{h}" rx="2.5" fill="{c}" '
                 f'style="animation-duration:{.7+rnd.random()*.9:.2f}s;animation-delay:-{rnd.random()*2:.2f}s"/>')

    ws = "".join(
        (f'<rect x="{46+i*34-13}" y="29" width="26" height="20" rx="10" fill="#f9a8d4"/><text x="{46+i*34}" y="43" text-anchor="middle" fill="#2a1238" font-weight="700">{i+1}</text>'
         if i == 1 else f'<text x="{46+i*34}" y="43" text-anchor="middle" fill="#a78bba">{i+1}</text>') for i in range(5))

    def window(x, y0, w, h, title):
        return (f'<rect x="{x}" y="{y0}" width="{w}" height="{h}" rx="16" fill="#1b0f27" fill-opacity=".72" stroke="url(#bd)" stroke-width="1.2"/>'
                f'<circle cx="{x+24}" cy="{y0+22}" r="5.5" fill="#f87171"/><circle cx="{x+44}" cy="{y0+22}" r="5.5" fill="#fdba74"/><circle cx="{x+64}" cy="{y0+22}" r="5.5" fill="#86efac"/>'
                f'<text x="{x+w/2}" y="{y0+26}" text-anchor="middle" fill="#a78bba" font-size="12">{title}</text>')

    wh = 440
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="'JetBrains Mono','Fira Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#150b20"/><stop offset=".55" stop-color="#2d1440"/><stop offset="1" stop-color="#4a1d55"/></linearGradient>
<linearGradient id="bd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f9a8d4" stop-opacity=".7"/><stop offset="1" stop-color="#c4b5fd" stop-opacity=".25"/></linearGradient>
<linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbcfe8"/><stop offset="1" stop-color="#c4b5fd"/></linearGradient>
<radialGradient id="moon"><stop offset="0" stop-color="#fff1f2"/><stop offset=".35" stop-color="#fbcfe8" stop-opacity=".55"/><stop offset="1" stop-color="#fbcfe8" stop-opacity="0"/></radialGradient>
<clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
<style>
.st{{animation:tw 4s ease-in-out infinite}} @keyframes tw{{0%,100%{{opacity:.15}}50%{{opacity:.9}}}}
.eq{{transform-box:fill-box;transform-origin:center;animation:eq 1s ease-in-out infinite}} @keyframes eq{{0%,100%{{transform:scaleY(.35)}}50%{{transform:scaleY(1.25)}}}}
.cur{{animation:bl 1.1s steps(1) infinite}} @keyframes bl{{50%{{opacity:0}}}}
</style>
</defs>
<g clip-path="url(#card)">
<rect width="{W}" height="{H}" fill="url(#bg)"/>
{stars}
<circle cx="760" cy="150" r="120" fill="url(#moon)" opacity=".5"/>
<g transform="translate(0,{H-560})"><path d="M0 470 L120 410 L230 450 L360 380 L500 440 L640 390 L780 445 L900 400 L1000 440 V560 H0Z" fill="#3b1a4d" opacity=".55"/>
<path d="M0 510 L160 465 L300 500 L450 455 L620 505 L790 470 L1000 510 V560 H0Z" fill="#2a1238" opacity=".8"/></g>
<rect x="24" y="20" width="{W-48}" height="36" rx="18" fill="#1b0f27" fill-opacity=".72" stroke="url(#bd)" stroke-width="1.2"/>
{ws}
<text x="{W/2}" y="43" text-anchor="middle" fill="#f3e8ff" font-weight="600">{esc(clock)}</text>
<circle cx="{W-176}" cy="38" r="4" fill="#86efac"/><text x="{W-164}" y="43" fill="#f3e8ff">{USER[:5]}@github</text>
{window(ax, ay, 360, wh, "portrait.ascii")}
{art_txt}
{window(rx, ay, 572, wh, "fastfetch")}
{"".join(rows)}
{sw}
<rect x="24" y="{H-110}" width="{W-48}" height="68" rx="18" fill="#1b0f27" fill-opacity=".72" stroke="url(#bd)" stroke-width="1.2"/>
<g fill="#f9a8d4"><ellipse cx="56" cy="{H-62}" rx="7" ry="5.5"/><rect x="61" y="{H-92}" width="3" height="31"/><path d="M64 {H-92} q14 4 10 18 q-3 -9 -10 -9z"/></g>
<text x="92" y="{H-80}" font-size="10" fill="#a78bba">now playing</text>
<text x="92" y="{H-62}" font-weight="700" fill="#f3e8ff">{esc(TRACK)}</text>
{bars}
<text x="{W/2}" y="{H-14}" text-anchor="middle" font-size="11" fill="#a78bba">building things for the terminal</text>
</g>
</svg>'''

if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(build())
    print("wrote", OUT)
