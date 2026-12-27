#!/usr/bin/env python3
"""Generates images/desktop.svg — Hyprland rice profile card with three workspaces.

The card auto-cycles Workspace 1 (interface) → 2 (tech stack) → 3 (projects) every 6s
using pure CSS. Live clock, GitHub contributions/streak, avatar ink-line portrait and repo
list are refreshed on every run. Drop-in replacement for the old generate.py.
"""
import base64, calendar, io, json, os, random, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from xml.sax.saxutils import escape as _esc

# ---------- EDIT ME ----------
USER = "manmoymondal"
TZ = "Asia/Kolkata"
ROLE = "Backend developer"
LOCATION = "West Bengal, IN · onchain"
FOCUS = "Rust, systems, bots"
LANGS = ["Rust", "TypeScript", "Python", "C++"]
FRONTEND = ["React", "HTML", "CSS"]
TOOLS = ["Linux", "Git", "Cloudflare"]
BUILDING = "TgFileToLinkBot"
EXPLORING = "system design"
TRACK = "lofi hip hop radio"
FEATURED = "EduCore"     # repo highlighted in the gh list + featured card on workspace 3
EMAIL = "monmoymondal46@gmail.com"   # shown in the contact line on workspace 1
X_HANDLE = "mond84888"               # shown in the contact line on workspace 1
GH = f"github.com/{USER}"
X_URL = f"x.com/{X_HANDLE}"
OUT = "images/desktop.svg"
# -----------------------------

# Fallbacks used if the GitHub API or avatar fetch fails.
FALLBACK_CONTRIB, FALLBACK_STREAK = 118, 1
FALLBACK_TOTAL_REPOS = 13  # 10 public + 3 private (used only if token & network fail)
FALLBACK_WEEKS = [0, 0, 0, 0, 0, 2, 0, 9, 0, 19, 30, 30]  # last 12 weekly totals (Sun–Sat)
# Public daily contributions for December 2026 (snapshot: 78 so far this month).
# When PROFILE_TOKEN is present the live GraphQL calendar (private-inclusive) replaces this.
FALLBACK_DAYS = {
    "2026-12-01": 0, "2026-12-02": 3, "2026-12-03": 3, "2026-12-04": 6, "2026-12-05": 5,
    "2026-12-06": 4, "2026-12-07": 2, "2026-12-08": 3, "2026-12-09": 3, "2026-12-10": 2,
    "2026-12-11": 13, "2026-12-12": 3, "2026-12-13": 0, "2026-12-14": 0, "2026-12-15": 4,
    "2026-12-16": 10, "2026-12-17": 15, "2026-12-18": 0, "2026-12-19": 2,
}
FALLBACK_REPOS = [
    ("EduCore", "JavaScript", "Dec 16", False),
    ("manmoymondal", "Python", "Dec 15", False),
    ("DevTinder", "JavaScript", "Dec 12", False),
    ("DevTinder-Fronted", "JavaScript", "Dec 07", False),
    ("Backend", "JavaScript", "Nov 05", False),
    ("HTML---Learning", "HTML", "Aug 30", False),
    ("cpp-stl-learning", "C++", "Aug 25", False),
    ("os-projects", "C", "Apr 26", False),
    ("calculator-project1", "C", "Mar 14", False),
    ("B.Tech-NIT-Trichy-CSE-23", "—", "Mar 14", True),
]
# Ink-line portrait shared by the user (cropped from their reference mockup and
# kept pixel-for-pixel; background keyed out to sit cleanly on the dark tile).
PORTRAIT_B64 = (
    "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"
    "QmCC"
)

MONO = "'JetBrains Mono','Fira Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# Runtime data (filled by refresh())
CONTRIB, STREAK, REPOS = FALLBACK_CONTRIB, FALLBACK_STREAK, FALLBACK_TOTAL_REPOS
WEEKS = FALLBACK_WEEKS
DAYS = FALLBACK_DAYS


def month_summary(days, today=None):
    """Current-month daily contribution counts + the stat row for the graph.

    Uses the live calendar when it has the current month; otherwise anchors on the
    latest snapshot month so offline/demo builds still render a full month.
    """
    today = today or datetime.now(ZoneInfo(TZ)).date()
    ym = today.strftime("%Y-%m")
    if not any(str(k).startswith(ym) for k in days):
        latest = max(days) if days else today.isoformat()
        today = date.fromisoformat(str(latest)[:10])
        ym = today.strftime("%Y-%m")
    y, m = int(ym[:4]), int(ym[5:7])
    last = calendar.monthrange(y, m)[1]
    counts = [0] * last
    for k, v in days.items():
        k = str(k)
        if k.startswith(ym + "-"):
            d = int(k[8:10])
            if 1 <= d <= last:
                counts[d - 1] = int(v or 0)
    upto = min(today.day, last)
    elapsed = counts[:upto]
    total = sum(elapsed)
    best = max(elapsed) if elapsed else 0
    best_day = (elapsed.index(best) + 1) if best > 0 else 0
    return {
        "year": y, "month": m, "last": last, "today": today.day,
        "counts": counts, "total": total, "best": best, "best_day": best_day,
        "active": sum(1 for c in elapsed if c > 0),
        "avg": total / max(1, upto),
        "label": today.strftime("%B %Y"),
        "best_label": date(y, m, best_day).strftime("%b %d").upper() if best_day else "",
    }


def nice_max(v):
    """Y-axis ceiling with ~15% headroom, sized to a readable even tick pair."""
    need = max(1, v) * 1.15
    for cap in (4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 2048):
        if need <= cap:
            return cap
    return int((need + 99) // 100 * 100)


def _portrait_mask_b64():
    """Build a soft 16-level luminance mask from the ink-line portrait alpha."""
    raw = base64.b64decode(PORTRAIT_B64)
    try:
        from PIL import Image, ImageFilter

        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        alpha = img.getchannel("A").filter(ImageFilter.GaussianBlur(0.3))
        mask = alpha.quantize(colors=16)
        buf = io.BytesIO()
        mask.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        # If Pillow is unavailable the RGBA source still works as a luminance mask.
        return PORTRAIT_B64


PASTEL_PORTRAIT_MASK_B64 = _portrait_mask_b64()


def esc(s):
    return _esc(str(s))


def art_lines(x, y, w, h):
    """Soft pastel ink-line portrait over a lavender -> periwinkle gradient."""
    return (
        f'<g class="portrait-art" data-mode="line-art">'
        f'<defs><mask id="portraitMask" maskUnits="userSpaceOnUse" '
        f'x="{x}" y="{y}" width="{w}" height="{h}">'
        f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" '
        f'href="data:image/png;base64,{PASTEL_PORTRAIT_MASK_B64}"/>'
        f'</mask></defs>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#11111b"/>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" '
        f'fill="url(#portraitInk)" mask="url(#portraitMask)" opacity=".70"/>'
        f'</g>'
    )


def streak_label(n):
    return f"{n} day" if n == 1 else f"{n} days"


def now():
    n = datetime.now(ZoneInfo(TZ))
    return {"clock": n.strftime("%a %d %b · %H:%M"), "date": n.strftime("%d %b"), "time": n.strftime("%H:%M")}


def _headers(accept="application/vnd.github+json"):
    h = {"User-Agent": f"{USER}-profile-card", "Accept": accept}
    tok = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        h["Authorization"] = f"Bearer {tok}"
    return h


def stats():
    """(contributions last year, current streak, last-12-week totals) — live from GitHub.

    Tries GitHub GraphQL when a token is set (PROFILE_TOKEN = owner PAT so private
    contributions are included, else GITHUB_TOKEN), then the public contributions
    calendar (no token needed), and only uses baked values if both are unreachable.
    """
    tok = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        q = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
          totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
        try:
            req = urllib.request.Request("https://api.github.com/graphql",
                json.dumps({"query": q, "variables": {"l": USER}}).encode(), _headers())
            cal = json.load(urllib.request.urlopen(req, timeout=20))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
            cur = datetime.now(ZoneInfo(TZ)).date()
            if days.get(cur.isoformat(), 0) == 0:
                cur -= timedelta(days=1)  # today may still be empty
            streak = 0
            while days.get(cur.isoformat(), 0) > 0:
                streak += 1
                cur -= timedelta(days=1)
            weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
            return cal["totalContributions"], streak, weekly[-12:], days
        except Exception as e:
            print("stats graphql fallback:", e)
    try:
        req = urllib.request.Request(
            f"https://github-contributions-api.jogruber.de/v4/{USER}?y=last",
            headers={"User-Agent": f"{USER}-profile-card"})
        data = json.load(urllib.request.urlopen(req, timeout=20))
        today = datetime.now(ZoneInfo(TZ)).date()
        days, weeks = {}, {}
        for d in data["contributions"]:
            dt = date.fromisoformat(d["date"])
            if dt > today:
                continue
            days[dt] = d["count"]
            sunday = dt - timedelta(days=(dt.weekday() + 1) % 7)
            weeks[sunday] = weeks.get(sunday, 0) + d["count"]
        cur = today if days.get(today, 0) > 0 else today - timedelta(days=1)
        streak = 0
        while days.get(cur, 0) > 0:
            streak += 1
            cur -= timedelta(days=1)
        weekly = [weeks[k] for k in sorted(weeks)][-12:]
        total = int(data.get("total", {}).get("lastYear", sum(days.values())))
        return total, streak, weekly, {k.isoformat(): v for k, v in days.items()}
    except Exception as e:
        print("stats fallback:", e)
        return FALLBACK_CONTRIB, FALLBACK_STREAK, FALLBACK_WEEKS, FALLBACK_DAYS


def fetch_repos():
    """Public repos, most recently updated first, via GitHub REST; falls back to baked list."""
    try:
        url = f"https://api.github.com/users/{USER}/repos?per_page=100&sort=updated"
        items = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=_headers()), timeout=20))
        if not isinstance(items, list) or not items:
            raise RuntimeError("empty repo list")
        return items
    except Exception as e:
        print("repos fallback:", e)
        return None


def fetch_repo_total():
    """Authenticated repo total (public + owned private) via /user; None if no owner PAT."""
    tok = os.environ.get("PROFILE_TOKEN")
    if not tok:
        return None
    try:
        req = urllib.request.Request("https://api.github.com/user",
            headers={"User-Agent": f"{USER}-profile-card",
                     "Accept": "application/vnd.github+json",
                     "Authorization": f"Bearer {tok}"})
        d = json.load(urllib.request.urlopen(req, timeout=20))
        private = d.get("owned_private_repos")
        if private is None:
            private = d.get("total_private_repos", 0)
        return int(d.get("public_repos", 0)) + int(private or 0)
    except Exception as e:
        print("repo total fallback:", e)
        return None


def clip(s, n):
    """Single-line trim with an ellipsis, so long song titles never overflow a tile."""
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def now_playing(station="lofi", timeout=8):
    """Current track on laut.fm, so the cava tile shows a real song; baked fallback offline."""
    fallback = {"title": TRACK, "artist": "beats to relax / study to",
                "elapsed": "01:24", "total": "03:00", "frac": 0.47, "fallback": True}
    try:
        req = urllib.request.Request(
            f"https://api.laut.fm/station/{station}/current_song",
            headers={"User-Agent": f"{USER}-profile-card"},
        )
        d = json.load(urllib.request.urlopen(req, timeout=timeout))
        title = (d.get("title") or "").strip()
        if not title:
            raise RuntimeError("no title")
        artist = ((d.get("artist") or {}).get("name") or "").strip()
        start = datetime.fromisoformat(d["started_at"])
        end = datetime.fromisoformat(d["ends_at"])
        total = max(1, int((end - start).total_seconds()))
        elapsed = min(total, max(0, int((datetime.now(start.tzinfo) - start).total_seconds())))
        return {
            "title": title,
            "artist": artist or "laut.fm/lofi",
            "elapsed": f"{elapsed // 60:02d}:{elapsed % 60:02d}",
            "total": f"{total // 60:02d}:{total % 60:02d}",
            "frac": elapsed / total,
            "fallback": False,
        }
    except Exception as e:
        print("now-playing fallback:", e)
        return fallback


# Catppuccin Mocha — secondary text lifted for contrast on dark tiles
CRUST, MANTLE, BASE = "#11111b", "#181825", "#1e1e2e"
S0, S1, S2 = "#313244", "#45475a", "#7f849c"
TEXT, SUB1, SUB0, OVER1 = "#cdd6f4", "#bac2de", "#bac2de", "#a6adc8"
MAUVE, PINK, BLUE, SKY = "#cba6f7", "#f5c2e7", "#89b4fa", "#89dceb"
GREEN, YELLOW, PEACH, RED = "#a6e3a1", "#f9e2af", "#fab387", "#f38ba8"
TEAL, LAVENDER, ROSEWATER = "#94e2d5", "#b4befe", "#f5e0dc"

# Small app-icon badges for the contact rows (vector, so they render the same in
# every browser, SVG viewer and GitHub README — no emoji-font dependency).
APP_ICON_PATHS = {
    "x": ("#0f1419", "#3b4252", "#ffffff",
          "M14.234 10.162 22.977 0h-2.072l-7.591 8.824L7.251 0H.258l9.168 13.343L.258 24H2.33"
          "l8.016-9.318L16.749 24h6.993zm-2.837 3.299-.929-1.329L3.076 1.56h3.182l5.965 8.532"
          ".929 1.329 7.754 11.09h-3.182z"),
    "github": ("#24292f", "#4c566a", "#f5f5f7",
               "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258"
               ".82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07"
               " 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236"
               " 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605"
               "-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523"
               ".105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138"
               " 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84"
               " 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22"
               " 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592"
               " 24 12.297c0-6.627-5.373-12-12-12"),
    "gmail": ("#0f1419", "#3b4252", "#f5f5f7",
              "M24 5.457v13.909c0 .904-.732 1.636-1.636 1.636h-3.819V11.73L12 16.64l-6.545-4.91"
              "v9.273H1.636A1.636 1.636 0 0 1 0 19.366V5.457c0-2.023 2.309-3.178 3.927-1.964"
              "L5.455 4.64 12 9.548l6.545-4.91 1.528-1.145C21.69 2.28 24 3.434 24 5.457z"),
}


def app_icon(kind, x, y, size=13.0):
    """Rounded-square app badge with the brand mark centred inside."""
    bg, stroke, fg, path = APP_ICON_PATHS[kind]
    inset = size * 0.19
    scale = (size - inset * 2) / 24
    return (
        f'<g class="app-icon app-icon-{kind}">'
        f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size * 0.28:.2f}" '
        f'fill="{bg}" stroke="{stroke}" stroke-width=".7"/>'
        f'<path transform="translate({x + inset:.2f} {y + inset:.2f}) scale({scale:.4f})" '
        f'fill="{fg}" d="{path}"/></g>'
    )

STATIC_CSS = """
.eq{transform-box:fill-box;transform-origin:center;animation:eq 1s ease-in-out infinite}
@keyframes eq{0%,100%{transform:scaleY(.22)}50%{transform:scaleY(1.12)}}
.cur{animation:bl 1.1s steps(1) infinite}
@keyframes bl{50%{opacity:0}}
.dot{animation:pulse 2.6s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:.35}50%{opacity:1}}
@media (prefers-reduced-motion: reduce){.eq,.cur,.dot{animation:none!important}}
"""

CYCLE_CSS = STATIC_CSS + """
.s1{animation:s1 18s linear infinite}
.s2{animation:s2 18s linear infinite}
.s3{animation:s3 18s linear infinite}
@keyframes s1{0%,31%{opacity:1}34.4%,96%{opacity:0}100%{opacity:1}}
@keyframes s2{0%,31%{opacity:0}34.4%,63%{opacity:1}66.4%,100%{opacity:0}}
@keyframes s3{0%,63%{opacity:0}66.4%,96%{opacity:1}100%{opacity:0}}
@media (prefers-reduced-motion: reduce){
  .s1{opacity:1!important;animation:none!important}
  .s2,.s3{opacity:0!important;animation:none!important}
}
"""



# ---------- workspace 2 / 3 helpers ----------
LANG_COLORS = {
    "JavaScript": YELLOW, "TypeScript": BLUE, "Python": BLUE, "C++": MAUVE, "C": SKY, "HTML": PEACH,
    "Rust": PEACH, "CSS": BLUE, "Shell": GREEN, "Java": RED, "Go": SKY, "C#": GREEN, "—": S2,
}
LANG_ORDER = ["JavaScript", "Python", "C++", "C", "HTML"]
LANG_PALETTE = [PEACH, BLUE, YELLOW, MAUVE, GREEN, SKY, PINK, TEAL, RED]
FRONT_PALETTE = [SKY, PEACH, BLUE, GREEN, PINK, YELLOW]
TOOL_PALETTE = [GREEN, RED, YELLOW, BLUE, MAUVE, SKY]


def colorize(items, palette):
    return [(label, palette[i % len(palette)]) for i, label in enumerate(items)]


def fallback_repo_data():
    langs = [("JavaScript", YELLOW), ("Python", BLUE), ("C++", MAUVE), ("C", SKY), ("HTML", PEACH)]
    rows = [(n, l, u) for n, l, u, _fork in FALLBACK_REPOS]
    originals = sum(1 for r in FALLBACK_REPOS if not r[3])
    return rows, len(FALLBACK_REPOS), originals, langs


def repos_data():
    """(rows[(name, lang, updated)], total, originals, language_pills) from GitHub."""
    items = fetch_repos()
    if items is None:
        return fallback_repo_data()
    items.sort(key=lambda r: (r.get("updated_at") or r.get("pushed_at") or "", not r.get("fork")), reverse=True)
    rows = []
    for r in items[:10]:
        stamp = (r.get("updated_at") or r.get("pushed_at") or "")[:10]
        try:
            upd = datetime.strptime(stamp, "%Y-%m-%d").strftime("%b %d")
        except ValueError:
            upd = "—"
        rows.append((r["name"], r.get("language") or "—", upd))
    counts = {}
    for r in items:
        if r.get("fork") or not r.get("language"):
            continue
        counts[r["language"]] = counts.get(r["language"], 0) + 1
    def order(lang):
        return LANG_ORDER.index(lang) if lang in LANG_ORDER else len(LANG_ORDER)
    top = sorted(counts.items(), key=lambda kv: (-kv[1], order(kv[0]), kv[0]))[:5]
    pills = [(name, LANG_COLORS.get(name, MAUVE)) for name, _ in top]
    originals = sum(1 for r in items if not r.get("fork"))
    return rows, len(items), originals, pills


def build_toml():
    """stack.toml shown in nvim on workspace 2 (20 lines)."""
    def kv(k, v):
        return [(k.ljust(10), MAUVE, False, False), ("= ", S1, False, False), (f'"{v}"', GREEN, False, False)]
    def arr(k, values):
        return [(k.ljust(10), MAUVE, False, False), ("= ", S1, False, False),
                ("[" + ", ".join(f'"{x}"' for x in values) + "]", GREEN, False, False)]
    def head(t):
        return [(t, BLUE, False, True)]
    return [
        [("# ~/.config/stack.toml", OVER1, True, False)], [],
        head("[identity]"),
        kv("role", ROLE), kv("location", LOCATION), kv("focus", FOCUS), [],
        head("[languages]"),
        arr("primary", LANGS[:1]), arr("working", LANGS[1:]), [],
        head("[frontend]"), arr("stack", FRONTEND), [],
        head("[tools]"), arr("daily", TOOLS), [],
        head("[now]"), kv("building", BUILDING), kv("exploring", EXPLORING),
    ]


def refresh():
    """Fetch live data once per run."""
    global CONTRIB, STREAK, REPOS, WEEKS, DAYS, REPO_DATA
    CONTRIB, STREAK, WEEKS, DAYS = stats()
    REPO_DATA = repos_data()
    REPOS = REPO_DATA[1]
    total_repos = fetch_repo_total()
    if total_repos is not None:
        REPOS = total_repos


def build(mode="cycle"):
    c = now()
    np = now_playing()
    date_txt, time_txt = c["clock"].split(" · ")
    W, H = 1000, 650
    rnd = random.Random(61)

    def tile(x, y, w, h, active=False):
        sh = f'<rect x="{x}" y="{y + 7}" width="{w}" height="{h}" rx="14" fill="#000" opacity=".42"/>'
        glow = ""
        if active:
            glow = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" '
                    f'stroke="url(#focus)" stroke-width="7" opacity=".26" filter="url(#soft)"/>')
        stroke = "url(#focus)" if active else S0
        sw = "2" if active else "1.2"
        body = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{MANTLE}" '
                f'fill-opacity=".94" stroke="{stroke}" stroke-width="{sw}"/>'
                f'<path d="M{x + 14} {y + 1} H{x + w - 14}" stroke="#fff" stroke-opacity=".10" stroke-width="1"/>')
        return sh + glow + body

    def wtitle(x, y, w, label, right, dot=MAUVE):
        return (
            f'<rect x="{x + 18}" y="{y - 5}" width="7" height="7" rx="2" fill="{dot}"/>'
            f'<text x="{x + 32}" y="{y + 1}" font-size="10.5" font-weight="600" fill="{TEXT}">{label}</text>'
            f'<text x="{x + w - 18}" y="{y + 1}" text-anchor="end" font-size="9.5" fill="{OVER1}">{right}</text>'
        )

    def chip(x, y, w, num, label, dot):
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="24" rx="8" fill="{BASE}" stroke="{S0}"/>'
            f'<circle cx="{x + 13}" cy="{y + 12}" r="2.8" fill="{dot}"/>'
            f'<text x="{x + 23}" y="{y + 16.2}" font-size="10.5" fill="{SUB1}">'
            f'<tspan font-weight="700" fill="{TEXT}">{num}</tspan> {esc(label)}</text>'
        )

    def pill(x, y, label, color, h=32, size=12.2):
        cw = size * 0.6
        pad = 14 if size > 11 else 11
        w = pad + 10 + len(label) * cw
        return (
            f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="9" fill="{color}" fill-opacity=".13" '
            f'stroke="{color}" stroke-opacity=".45"/>'
            f'<circle cx="{x + pad}" cy="{y + h / 2}" r="2.8" fill="{color}"/>'
            f'<text x="{x + pad + 10}" y="{y + h / 2 + size * .36:.1f}" font-size="{size}" fill="{color}">{esc(label)}</text>',
            w,
        )

    def hint(active):
        # Bolder, pill-style bottom tabs so the interactivity is obvious at a glance.
        tabs = [(1, "interface", 326, 108), (2, "tech stack", 442, 120), (3, "projects", 570, 104)]
        out = []
        for n, label, x, w in tabs:
            on = n == active
            fill = MAUVE if on else BASE
            fill_op = ".18" if on else ".55"
            stroke = MAUVE if on else S1
            stroke_op = ".85" if on else "1"
            text_col = TEXT if on else SUB1
            num_col = PINK if on else SUB1
            weight = "700" if on else "600"
            out.append(
                f'<rect x="{x}" y="588" width="{w}" height="27" rx="13.5" fill="{fill}" fill-opacity="{fill_op}" '
                f'stroke="{stroke}" stroke-opacity="{stroke_op}" stroke-width="{1.4 if on else 1}"/>'
                f'<text x="{x + w / 2}" y="606.3" text-anchor="middle" font-size="12" font-weight="{weight}" '
                f'xml:space="preserve"><tspan fill="{num_col}">{n}</tspan><tspan fill="{text_col}"> {label}</tspan></text>'
            )
        return "".join(out)

    def ws_overlay(n, title):
        x = 60 + (n - 1) * 30
        return (
            f'<rect x="{x}" y="20" width="26" height="24" rx="7" fill="{MAUVE}"/>'
            f'<text x="{x + 13}" y="36.4" text-anchor="middle" font-size="11.5" font-weight="700" fill="{CRUST}">{n}</text>'
            f'<text x="500" y="36.4" text-anchor="middle" font-size="10.6" fill="{SUB0}">'
            f'<tspan fill="{MAUVE}">●</tspan>  {title}</text>'
        )

    def code_line(y, n, spans, size=11.2):
        body = ""
        for txt, col, italic, bold in spans:
            attrs = (' font-style="italic"' if italic else '') + (' font-weight="700"' if bold else '')
            body += f'<tspan fill="{col}"{attrs}>{esc(txt)}</tspan>'
        return (f'<text x="52" y="{y}" text-anchor="end" font-size="9.2" fill="{S2}">{n}</text>'
                f'<text x="68" y="{y}" font-size="{size}" xml:space="preserve">{body}</text>')

    # ---- waybar base ----
    ws_base = ""
    for i in range(3):
        x = 60 + i * 30
        ws_base += f'<text x="{x + 13}" y="36.4" text-anchor="middle" font-size="11" fill="{SUB0}">{i + 1}</text>'

    modules = (
        f'<text x="966" y="36.4" text-anchor="end" font-size="9.8" fill="{SUB0}">'
        f'{date_txt}<tspan fill="{S1}">  ·  </tspan>'
        f'<tspan font-weight="700" fill="{TEXT}">{time_txt}</tspan></text>'
    )

    # ================= WORKSPACE 1 — interface =================
    bars = ""
    for i in range(56):
        h = rnd.randint(7, 44)
        bars += (f'<rect class="eq" x="{424 + i * 9.6:.1f}" y="{512 - h / 2:.1f}" width="4.4" height="{h}" rx="2.2" '
                 f'fill="url(#cava)" opacity=".92" '
                 f'style="animation-duration:{.62 + rnd.random() * .85:.2f}s;animation-delay:-{rnd.random() * 1.6:.2f}s"/>')

    scene1 = ws_overlay(1, "~/profile  —  kitty")
    scene1 += tile(14, 62, 378, 504, active=True)
    scene1 += wtitle(14, 86, 378, "portrait.ascii", "kitty · zsh")
    scene1 += f'<line x1="30" y1="98" x2="376" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene1 += art_lines(51, 114, 304, 304)
    scene1 += (f'<text x="38" y="446" font-size="11.8" xml:space="preserve"><tspan fill="{GREEN}">$</tspan>'
               f'<tspan fill="{PINK}"> whoami</tspan><tspan x="110" fill="{TEXT}" font-weight="700">manmoymondal</tspan></text>'
               f'<rect class="cur" x="198" y="434.5" width="7" height="13" rx="1" fill="{MAUVE}"/>')
    scene1 += (f'<text x="38" y="471" font-size="11.8" xml:space="preserve"><tspan fill="{GREEN}">$</tspan>'
               f'<tspan fill="{PINK}"> cat contact.txt</tspan></text>'
               f'<path d="M35 485.5 V534 M35 492 H41.5 M35 513 H41.5 M35 534 H41.5" fill="none" stroke="{S1}" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round"/>'
               + app_icon("x", 44, 485.5)
               + app_icon("github", 44, 506.5)
               + app_icon("gmail", 44, 527.5)
               + f'<text x="62" y="496" font-size="10.2" fill="{SKY}">{esc(X_URL)}</text>'
               f'<text x="62" y="517" font-size="10.2" fill="{BLUE}">{esc(GH)}</text>'
               f'<text x="62" y="538" font-size="10.2" fill="{MAUVE}">{esc(EMAIL)}</text>')

    # fastfetch tile — "Recruiter pack": positioning, status, live daily activity graph
    scene1 += tile(402, 62, 584, 300)
    scene1 += wtitle(402, 86, 584, "fastfetch", "catppuccin · mocha", BLUE)
    scene1 += f'<line x1="418" y1="98" x2="970" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene1 += (f'<text x="426" y="123" font-size="13" xml:space="preserve"><tspan fill="{GREEN}">$</tspan>'
               f'<tspan fill="{PINK}"> fastfetch</tspan></text>'
               f'<text x="426" y="146" font-size="15.8" font-weight="700" fill="{TEXT}">manmoy<tspan fill="{MAUVE}">@linux</tspan></text>'
               f'<text x="426" y="165" font-size="12.6" fill="{SUB1}">Backend systems, APIs to the metal.</text>')
    tree_rows = [
        ("role", ROLE, TEXT, False),
        ("focus", "systems · bots · tooling", TEXT, False),
        ("status", "open to internships", GREEN, True),
    ]
    for i, (k, v, col, dot) in enumerate(tree_rows):
        yy = 192 + i * 21
        g = "└─" if i == len(tree_rows) - 1 else "├─"
        scene1 += (f'<text x="428" y="{yy}" font-size="12.6" fill="{S2}">{g}</text>'
                   f'<text x="446" y="{yy}" font-size="13" fill="{MAUVE}">{k}</text>'
                   f'<text x="510" y="{yy}" font-size="13" fill="{col}">{esc(v)}</text>')
        if dot:
            scene1 += f'<circle cx="500" cy="{yy - 3.8}" r="2.8" fill="{GREEN}"/>'

    # compact stack + flagship projects visible on the home pane
    scene1 += (f'<text x="428" y="258" font-size="9.2" font-weight="700" letter-spacing="1.4" fill="{OVER1}">STACK &amp; FLAGSHIPS</text>'
               f'<text x="428" y="280" font-size="13" fill="{SUB1}">C · Node.js · Express</text>'
               f'<text x="428" y="300" font-size="13" fill="{SUB1}">PostgreSQL · Prisma</text>'
               f'<text x="428" y="323" font-size="13" xml:space="preserve"><tspan fill="{PINK}" font-weight="700">m2m</tspan>'
               f'<tspan fill="{SUB1}"> interpreter</tspan><tspan fill="{OVER1}"> · C</tspan></text>'
               f'<text x="428" y="342" font-size="13" xml:space="preserve"><tspan fill="{YELLOW}" font-weight="700">EduCore</tspan>'
               f'<tspan fill="{SUB1}"> · e-learning platform</tspan></text>')

    # activity graph — daily current-month bars, dotted history + solid peak/today
    RX, RW, CH_X0, CH_X1 = 716, 246, 736, 962
    CH_TOP, CH_BOT = 183, 310
    ch_h = CH_BOT - CH_TOP
    md = month_summary(DAYS)
    ycap = nice_max(md["best"])
    scene1 += f'<line x1="700" y1="108" x2="700" y2="344" stroke="{S0}"/>'
    scene1 += (f'<text x="{RX}" y="118" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{SUB1}">ACTIVITY</text>'
               f'<text x="962" y="118" text-anchor="end" font-size="8.6" fill="{OVER1}">daily · {md["label"]}</text>')

    best_lab = f"BEST {md['best_label']}" if md["best"] > 0 else "BEST DAY"
    stat_cells = [
        (str(md["total"]), "THIS MONTH"),
        (str(md["best"]), best_lab),
        (str(md["active"]), "ACTIVE DAYS"),
        (f"{STREAK}d", "STREAK"),
    ]
    cell_w = RW / len(stat_cells)
    for i, (num, label) in enumerate(stat_cells):
        sx = RX + i * cell_w
        for k, (gy1, gy2) in enumerate([(142.0, 150.0), (137.0, 150.0), (139.5, 150.0)]):
            lx = sx + 1.5 + k * 2.8
            scene1 += (f'<line x1="{lx:.1f}" y1="{gy1}" x2="{lx:.1f}" y2="{gy2}" stroke="{MAUVE}" '
                       f'stroke-width="1.6" stroke-linecap="round" stroke-dasharray="1.4 1.9" opacity=".95"/>')
        num_size = 13.8 if len(num) >= 4 else 14.6
        scene1 += (f'<text x="{sx + 13.5:.1f}" y="148.2" font-size="{num_size}" font-weight="700" fill="{TEXT}">{esc(num)}</text>'
                   f'<text x="{sx:.1f}" y="162.5" font-size="8.6" letter-spacing=".1" fill="{SUB1}">{esc(label)}</text>')

    # chart axes + bars
    mid_y = (CH_TOP + CH_BOT) / 2
    scene1 += (f'<line x1="{CH_X0}" y1="{mid_y:.1f}" x2="{CH_X1}" y2="{mid_y:.1f}" '
               f'stroke="{S0}" stroke-opacity=".65" stroke-dasharray="1.5 3"/>'
               f'<line x1="{CH_X0}" y1="{CH_TOP}" x2="{CH_X1}" y2="{CH_TOP}" stroke="{S0}" stroke-opacity=".65" stroke-dasharray="1.5 3"/>'
               f'<line x1="{CH_X0}" y1="{CH_BOT}" x2="{CH_X1}" y2="{CH_BOT}" stroke="{S0}"/>')
    for tick_y, tick_v in [(CH_TOP, ycap), (mid_y, ycap // 2), (CH_BOT, 0)]:
        scene1 += f'<text x="730" y="{tick_y + 2.8:.1f}" text-anchor="end" font-size="7.8" fill="{OVER1}">{tick_v}</text>'

    last_day = md["last"]
    day_step = (CH_X1 - CH_X0) / last_day
    bw = min(4.8, max(2.2, day_step * 0.64))
    for i in range(last_day):
        day = i + 1
        if day > md["today"]:
            continue
        cx = CH_X0 + (i + 0.5) * day_step
        bx = cx - bw / 2
        v = md["counts"][i]
        if v <= 0:
            scene1 += f'<rect x="{bx:.1f}" y="{CH_BOT - 1.3:.1f}" width="{bw:.2f}" height="1.3" rx=".65" fill="{S1}" opacity=".85"/>'
            continue
        bh = max(2.4, v / ycap * ch_h)
        fill = "url(#bars)" if (day == md["best_day"] or day == md["today"]) else "url(#dots)"
        scene1 += f'<rect x="{bx:.1f}" y="{CH_BOT - bh:.1f}" width="{bw:.2f}" height="{bh:.1f}" rx="1.2" fill="{fill}"/>'

    # Today marker (arrow pointing at today's bar)
    tday = md["today"]
    tcx = CH_X0 + (tday - 0.5) * day_step
    tv = md["counts"][tday - 1] if 1 <= tday <= last_day else 0
    ttop = CH_BOT - (max(2.4, tv / ycap * ch_h) if tv > 0 else 0)
    ty = max(CH_TOP + 8.6, ttop - 10.8)
    scene1 += (f'<text x="{tcx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="8.2" font-weight="700" fill="{PINK}">Today</text>'
               f'<path d="M{tcx - 3.3:.1f} {ty + 2.4:.1f} H{tcx + 3.3:.1f} L{tcx:.1f} {ty + 6.8:.1f} Z" fill="{PINK}"/>')

    # x-axis ticks
    for d in sorted(set([1, 5, 10, 15, 20, 25, last_day])):
        if d > last_day:
            continue
        cx = CH_X0 + (d - 0.5) * day_step
        tick_col = PINK if d == tday else S2
        scene1 += f'<text x="{cx:.1f}" y="{CH_BOT + 13.2}" text-anchor="middle" font-size="7.8" fill="{tick_col}">{d}</text>'

    # footer keeps the live last-year contributions + repository totals visible
    scene1 += (f'<text x="{RX}" y="343" font-size="9.6" xml:space="preserve">'
               f'<tspan fill="{PINK}">●</tspan><tspan fill="{TEXT}" font-weight="700"> {CONTRIB}</tspan>'
               f'<tspan fill="{OVER1}"> contributions</tspan></text>'
               f'<text x="962" y="343" text-anchor="end" font-size="9.6" xml:space="preserve">'
               f'<tspan fill="{BLUE}">●</tspan><tspan fill="{TEXT}" font-weight="700"> {REPOS}</tspan>'
               f'<tspan fill="{OVER1}"> repositories</tspan></text>')

    np_label = "last played · laut.fm" if np.get("fallback") else "now playing · laut.fm"
    scene1 += tile(402, 372, 584, 194)
    scene1 += wtitle(402, 396, 584, "cava", np_label, PINK)
    scene1 += f'<line x1="418" y1="406" x2="970" y2="406" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene1 += (f'<rect x="424" y="414" width="50" height="50" rx="10" fill="url(#art)"/>'
               f'<text x="449" y="450" text-anchor="middle" font-size="22" font-weight="700" fill="{CRUST}">♪</text>'
               f'<text x="488" y="436" font-size="18" font-weight="700" fill="{TEXT}">{esc(clip(np["title"], 38))}</text>'
               f'<text x="488" y="454" font-size="11" xml:space="preserve">'
               f'<tspan fill="{SUB0}">{esc(clip(np["artist"], 34))}</tspan>'
               f'<tspan fill="{OVER1}">  ·  laut.fm</tspan></text>'
               f'<text x="962" y="454" text-anchor="end" font-size="10" fill="{OVER1}">vol 62%</text>'
               f'<text x="424" y="554" font-size="9.6" fill="{OVER1}">{np["elapsed"]}</text>'
               f'<text x="962" y="554" text-anchor="end" font-size="9.6" fill="{OVER1}">{np["total"]}</text>')
    scene1 += bars + (f'<line x1="424" y1="540" x2="962" y2="540" stroke="{S0}" stroke-opacity=".7" stroke-width="2"/>'
                      f'<line x1="424" y1="540" x2="{424 + np["frac"] * 538:.1f}" y2="540" stroke="{PINK}" '
                      f'stroke-width="2" stroke-linecap="round"/>')

    # ================= WORKSPACE 2 — tech stack =================
    toml_lines = build_toml()

    scene2 = ws_overlay(2, "~/stack  —  stack.toml")
    scene2 += tile(14, 62, 378, 504, active=True)
    scene2 += wtitle(14, 86, 378, "stack.toml", "nvim · toml", BLUE)
    scene2 += f'<line x1="30" y1="98" x2="376" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    for i, spans in enumerate(toml_lines):
        scene2 += code_line(132 + i * 19.4, i + 1, spans)
    scene2 += (f'<rect class="cur" x="251.4" y="488" width="1.9" height="13.5" fill="{TEXT}"/>'
               f'<rect x="30" y="522" width="346" height="30" rx="6" fill="{BASE}" stroke="{S0}"/>'
               f'<rect x="38" y="528" width="58" height="18" rx="4" fill="{GREEN}" fill-opacity=".16"/>'
               f'<text x="67" y="541" text-anchor="middle" font-size="9.2" font-weight="700" fill="{GREEN}">NORMAL</text>'
               f'<text x="106" y="541" font-size="10" fill="{TEXT}">stack.toml</text>'
               f'<text x="368" y="541" text-anchor="end" font-size="9" fill="{OVER1}">toml · utf-8 · ln 20</text>')

    scene2 += tile(402, 62, 584, 300)
    scene2 += wtitle(402, 86, 584, "fastfetch --stack", "catppuccin · mocha", BLUE)
    scene2 += f'<line x1="418" y1="98" x2="970" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene2 += (f'<text x="428" y="127" font-size="20" font-weight="700" letter-spacing="1.2" fill="{TEXT}">TECH STACK</text>'
               f'<text x="962" y="126" text-anchor="end" font-size="9.6" fill="{OVER1}">{len(LANGS):02d} · {len(FRONTEND):02d} · {len(TOOLS):02d}</text>'
               f'<line x1="428" y1="138" x2="962" y2="138" stroke="{S0}"/>')
    stack_rows = [
        (160, 170, "LANGUAGES", f"{len(LANGS):02d}", colorize(LANGS, LANG_PALETTE)),
        (226, 236, "FRONTEND", f"{len(FRONTEND):02d}", colorize(FRONTEND, FRONT_PALETTE)),
        (292, 302, "TOOLS", f"{len(TOOLS):02d}", colorize(TOOLS, TOOL_PALETTE)),
    ]
    for ly, py, label, cnt, items in stack_rows:
        scene2 += (f'<text x="428" y="{ly}" font-size="9.6" font-weight="700" letter-spacing="1.5" fill="{OVER1}">{label}</text>'
                   f'<text x="962" y="{ly}" text-anchor="end" font-size="9.6" fill="{S2}">{cnt}</text>')
        px = 428
        for lab, col in items:
            s, w = pill(px, py, lab, col)
            scene2 += s
            px += w + 8
    scene2 += f'<text x="962" y="350" text-anchor="end" font-size="9.4" fill="{OVER1}">focus · Rust, systems, bots</text>'

    scene2 += tile(402, 372, 584, 194)
    scene2 += wtitle(402, 396, 584, "now", "hyprland · 2", PINK)
    scene2 += f'<line x1="418" y1="406" x2="970" y2="406" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene2 += (f'<text x="428" y="432" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">BUILDING</text>'
               f'<text x="428" y="460" font-size="18" font-weight="700" fill="{TEXT}">{esc(BUILDING)}</text>'
               f'<text x="428" y="478" font-size="10.2" fill="{OVER1}">in progress · Rust · bots</text>'
               f'<line x1="700" y1="424" x2="700" y2="486" stroke="{S0}"/>'
               f'<text x="724" y="432" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">EXPLORING</text>'
               f'<text x="724" y="460" font-size="18" font-weight="700" fill="{SKY}">{esc(EXPLORING)}</text>'
               f'<text x="724" y="478" font-size="10.2" fill="{OVER1}">architecture · scaling</text>'
               f'<line x1="418" y1="502" x2="970" y2="502" stroke="{S0}"/>'
               f'<rect x="428" y="512" width="30" height="30" rx="7" fill="url(#art)"/>'
               f'<text x="443" y="533" text-anchor="middle" font-size="14" font-weight="700" fill="{CRUST}">♪</text>'
               f'<text x="468" y="524" font-size="11.8" font-weight="600" fill="{TEXT}">{esc(clip(np["title"], 28))}</text>'
               f'<text x="468" y="538" font-size="9" fill="{OVER1}">{esc(clip(np["artist"], 26))} · laut.fm</text>')
    for i in range(24):
        h = rnd.randint(5, 24)
        scene2 += (f'<rect class="eq" x="{700 + i * 11:.1f}" y="{528 - h / 2:.1f}" width="4" height="{h}" rx="2" '
                   f'fill="url(#cava)" opacity=".9" '
                   f'style="animation-duration:{.65 + rnd.random() * .8:.2f}s;animation-delay:-{rnd.random() * 1.5:.2f}s"/>')

    # ================= WORKSPACE 3 — projects =================
    repos_rows, total_repos, original_repos, lang_pills = REPO_DATA

    scene3 = ws_overlay(3, "~/projects  —  gh")
    scene3 += tile(14, 62, 378, 504, active=True)
    scene3 += wtitle(14, 86, 378, "projects", "gh · zsh", YELLOW)
    scene3 += f'<line x1="30" y1="98" x2="376" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene3 += (f'<text x="44" y="128" font-size="11.2" xml:space="preserve"><tspan fill="{GREEN}">$</tspan> '
               f'<tspan fill="{SUB1}">gh</tspan><tspan fill="{TEXT}"> repo list --limit 10</tspan></text>'
               f'<text x="58" y="158" font-size="8.8" font-weight="700" letter-spacing="1.1" fill="{OVER1}">NAME</text>'
               f'<text x="252" y="158" font-size="8.8" font-weight="700" letter-spacing="1.1" fill="{OVER1}">LANG</text>'
               f'<text x="368" y="158" text-anchor="end" font-size="8.8" font-weight="700" letter-spacing="1.1" fill="{OVER1}">UPDATED</text>'
               f'<line x1="38" y1="166" x2="368" y2="166" stroke="{S0}"/>')
    for i, (name, lang, upd) in enumerate(repos_rows):
        y = 190 + i * 24.3
        col = LANG_COLORS.get(lang, MAUVE)
        if name == FEATURED:
            scene3 += f'<rect x="38" y="{y - 13:.1f}" width="332" height="19" rx="5" fill="{MAUVE}" fill-opacity=".09"/>'
        scene3 += (f'<circle cx="46" cy="{y - 3.4:.1f}" r="2.6" fill="{col}"/>'
                   f'<text x="58" y="{y:.1f}" font-size="10.6" font-weight="{"700" if name == FEATURED else "400"}" fill="{TEXT}">{esc(name)}</text>'
                   f'<text x="252" y="{y - .2:.1f}" font-size="9.6" fill="{col}">{esc(lang)}</text>'
                   f'<text x="368" y="{y - .2:.1f}" text-anchor="end" font-size="9.2" fill="{S2}">{esc(upd)}</text>')
    scene3 += (f'<line x1="38" y1="428" x2="368" y2="428" stroke="{S0}"/>'
               f'<text x="38" y="452" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">LANGUAGES</text>')
    px = 38
    for lab, col in lang_pills:
        s, w = pill(px, 462, lab, col, h=24, size=9.5)
        scene3 += s
        px += w + 5
    scene3 += (f'<text x="38" y="538" font-size="11.5" fill="{GREEN}">$</text>'
               f'<rect class="cur" x="48" y="526.5" width="7" height="13" rx="1" fill="{MAUVE}"/>'
               f'<text x="368" y="538" text-anchor="end" font-size="9.2" fill="{OVER1}">{total_repos} public repos · {original_repos} original</text>')

    # EduCore — featured project
    scene3 += tile(402, 62, 584, 256)
    scene3 += wtitle(402, 86, 584, "EduCore", "featured · public", YELLOW)
    scene3 += f'<line x1="418" y1="98" x2="970" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene3 += (f'<text x="428" y="146" font-size="26" font-weight="700" fill="{TEXT}">EduCore</text>'
               f'<text x="962" y="144" text-anchor="end" font-size="16" fill="{BLUE}">↗</text>'
               f'<text x="428" y="172" font-size="12.2" fill="{SUB1}">Full-stack learning management platform</text>'
               f'<text x="428" y="190" font-size="11.6" fill="{SUB0}">Student · Instructor · Admin portals · JWT auth · courses</text>'
               f'<text x="428" y="207" font-size="11.6" fill="{SUB0}">Express + Prisma + PostgreSQL · video &amp; PDF lessons</text>'
               f'<text x="428" y="234" font-size="9.2" font-weight="700" letter-spacing="1.4" fill="{OVER1}">STACK</text>')
    px = 428
    for lab, col in [("JavaScript", YELLOW), ("Express", GREEN), ("Prisma", MAUVE), ("PostgreSQL", BLUE), ("JWT", RED), ("Tailwind", SKY)]:
        s, w = pill(px, 244, lab, col, h=26, size=10.2)
        scene3 += s
        px += w + 7
    scene3 += f'<text x="428" y="296" font-size="10.6" fill="{BLUE}">↗ github.com/manmoymondal/EduCore</text>'

    # DevTinder / MergeMates
    scene3 += tile(402, 328, 287, 238)
    scene3 += wtitle(402, 352, 287, "DevTinder", "public", GREEN)
    scene3 += f'<line x1="414" y1="362" x2="677" y2="362" stroke="{S0}"/>'
    scene3 += (f'<text x="422" y="392" font-size="19" font-weight="700" fill="{TEXT}">MergeMates</text>'
               f'<text x="422" y="416" font-size="10.8" fill="{SUB0}">Matches developers by tech stack</text>'
               f'<text x="422" y="432" font-size="10.8" fill="{SUB0}">and goals so they can build together.</text>'
               f'<text x="422" y="452" font-size="9.2" font-weight="700" letter-spacing="1.3" fill="{OVER1}">STACK</text>')
    for row_y, items in [(460, [("Express", GREEN), ("MongoDB", TEAL), ("Redis", RED)]),
                         (488, [("Socket.IO", SKY), ("Razorpay", MAUVE), ("AWS SES", YELLOW)])]:
        px = 422
        for lab, col in items:
            s, w = pill(px, row_y, lab, col, h=22, size=9.5)
            scene3 += s
            px += w + 5
    scene3 += f'<text x="422" y="540" font-size="9.5" fill="{BLUE}">↗ github.com/manmoymondal/DevTinder</text>'

    # TgFileToLinkBot — building
    scene3 += tile(699, 328, 287, 238)
    scene3 += wtitle(699, 352, 287, "TgFileToLinkBot", "wip", PEACH)
    scene3 += f'<line x1="711" y1="362" x2="974" y2="362" stroke="{S0}"/>'
    scene3 += (f'<text x="719" y="392" font-size="16" font-weight="700" fill="{TEXT}">TgFileToLinkBot</text>'
               f'<text x="719" y="414" font-size="10.8" fill="{SUB0}">Telegram bot that turns files</text>'
               f'<text x="719" y="430" font-size="10.8" fill="{SUB0}">into shareable links.</text>')
    px = 719
    for lab, col in [("Rust", PEACH), ("systems", SKY), ("bots", GREEN)]:
        s, w = pill(px, 444, lab, col, h=22, size=9.5)
        scene3 += s
        px += w + 5
    scene3 += (f'<rect x="711" y="478" width="263" height="62" rx="8" fill="{CRUST}" stroke="{S0}"/>'
               f'<text x="723" y="498" font-size="9.6" xml:space="preserve"><tspan fill="{GREEN}">$</tspan><tspan fill="{TEXT}"> cargo run --release</tspan></text>'
               f'<text x="723" y="517" font-size="9.6" fill="{GREEN}">Finished release in 0.42s</text>'
               f'<text x="723" y="532" font-size="9" fill="{OVER1}">bot online · waiting for files</text>')

    scene1 += hint(1)
    scene2 += hint(2)
    scene3 += hint(3)

    # ================= assemble =================
    css = CYCLE_CSS if mode == "cycle" else STATIC_CSS
    if mode == "cycle":
        scenes = f'<g class="s1">{scene1}</g><g class="s2">{scene2}</g><g class="s3">{scene3}</g>'
    else:
        scenes = {"1": scene1, "2": scene2, "3": scene3}[str(mode)]

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{MONO}" font-size="13">
<defs>
  <linearGradient id="wall" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0b14"/><stop offset=".5" stop-color="#151522"/><stop offset="1" stop-color="#1b1b2c"/></linearGradient>
  <radialGradient id="gMauve"><stop offset="0" stop-color="{MAUVE}" stop-opacity=".30"/><stop offset="1" stop-color="{MAUVE}" stop-opacity="0"/></radialGradient>
  <radialGradient id="gBlue"><stop offset="0" stop-color="{BLUE}" stop-opacity=".24"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
  <radialGradient id="gPink"><stop offset="0" stop-color="{PINK}" stop-opacity=".18"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
  <radialGradient id="gTeal"><stop offset="0" stop-color="{TEAL}" stop-opacity=".14"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>
  <linearGradient id="focus" x1="14" y1="62" x2="392" y2="566" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{MAUVE}"/><stop offset=".45" stop-color="{PINK}"/><stop offset=".75" stop-color="{BLUE}"/><stop offset="1" stop-color="{TEAL}"/></linearGradient>
  <linearGradient id="ag" x1="38" y1="132" x2="38" y2="465" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{ROSEWATER}"/><stop offset=".35" stop-color="{PINK}"/><stop offset=".68" stop-color="{MAUVE}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
  <linearGradient id="cava" x1="424" y1="0" x2="962" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{PINK}"/><stop offset=".38" stop-color="{MAUVE}"/><stop offset=".72" stop-color="{BLUE}"/><stop offset="1" stop-color="{SKY}"/></linearGradient>
  <linearGradient id="bars" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{MAUVE}"/><stop offset=".55" stop-color="{PINK}"/><stop offset="1" stop-color="{LAVENDER}"/></linearGradient>
  <pattern id="dots" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="{MAUVE}" fill-opacity=".26"/><circle cx=".7" cy=".7" r=".55" fill="{PINK}" fill-opacity=".95"/></pattern>
  <linearGradient id="logo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MAUVE}"/><stop offset=".55" stop-color="{PINK}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
  <linearGradient id="art" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{PINK}"/><stop offset=".5" stop-color="{MAUVE}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
  <linearGradient id="portraitInk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{MAUVE}"/><stop offset="1" stop-color="{LAVENDER}"/></linearGradient>
  <pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse"><path d="M34 0H0V34" fill="none" stroke="{TEXT}" stroke-opacity=".035"/></pattern>
  <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <style>{css}</style>
</defs>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#wall)"/>
  <circle cx="150" cy="120" r="380" fill="url(#gMauve)"/>
  <circle cx="900" cy="170" r="400" fill="url(#gBlue)"/>
  <circle cx="860" cy="620" r="330" fill="url(#gPink)"/>
  <circle cx="60" cy="640" r="330" fill="url(#gTeal)"/>
  <rect width="{W}" height="{H}" fill="url(#grid)"/>
  <circle cx="500" cy="330" r="300" fill="none" stroke="{TEXT}" stroke-opacity=".04" stroke-width="1.2"/>

  <!-- waybar (base) -->
  <rect x="14" y="16" width="972" height="40" rx="12" fill="#000" opacity=".35"/>
  <rect x="14" y="12" width="972" height="40" rx="12" fill="{CRUST}" fill-opacity=".92" stroke="{S0}"/>
  <rect x="28" y="21" width="22" height="22" rx="7" fill="url(#logo)"/>
  <path d="M39 26 L44 31 L39 36 L34 31 Z" fill="{CRUST}" opacity=".8"/>
  {ws_base}
  <line x1="162" y1="22" x2="162" y2="42" stroke="{S0}"/>
  {modules}

  {scenes}

  <text x="500" y="640" text-anchor="middle" font-size="9.4" letter-spacing="2.2" fill="{S2}">BUILDING THINGS FOR THE TERMINAL</text>
</g>
</svg>'''
    return svg


def build_mobile(mode):
    """Mobile-first vertical stack of the same panes (portrait, fastfetch, cava, etc.)."""
    c = now()
    np = now_playing()
    date_txt, time_txt = c["clock"].split(" · ")
    W, H = 440, 1220
    rnd = random.Random(61)
    md = month_summary(DAYS)

    def tile(x, y, w, h, active=False):
        sh = f'<rect x="{x}" y="{y + 6}" width="{w}" height="{h}" rx="14" fill="#000" opacity=".42"/>'
        glow = ""
        if active:
            glow = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" '
                    f'stroke="url(#focus)" stroke-width="6" opacity=".24" filter="url(#soft)"/>')
        stroke = "url(#focus)" if active else S0
        sw = "2" if active else "1.2"
        body = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{MANTLE}" '
                f'fill-opacity=".94" stroke="{stroke}" stroke-width="{sw}"/>'
                f'<path d="M{x + 14} {y + 1} H{x + w - 14}" stroke="#fff" stroke-opacity=".10" stroke-width="1"/>')
        return sh + glow + body

    def wtitle(x, y, w, label, right, dot=MAUVE):
        return (
            f'<rect x="{x + 16}" y="{y - 5}" width="7" height="7" rx="2" fill="{dot}"/>'
            f'<text x="{x + 30}" y="{y + 1}" font-size="10.8" font-weight="600" fill="{TEXT}">{label}</text>'
            f'<text x="{x + w - 16}" y="{y + 1}" text-anchor="end" font-size="9.4" fill="{OVER1}">{right}</text>'
        )

    def pill(x, y, label, color, h=24, size=10.2):
        cw = size * 0.6
        pad = 11
        w = pad + 9 + len(label) * cw
        return (
            f'<rect x="{x}" y="{y}" width="{w:.1f}" height="{h}" rx="8" fill="{color}" fill-opacity=".13" '
            f'stroke="{color}" stroke-opacity=".45"/>'
            f'<circle cx="{x + pad}" cy="{y + h / 2}" r="2.5" fill="{color}"/>'
            f'<text x="{x + pad + 9}" y="{y + h / 2 + size * .36:.1f}" font-size="{size}" fill="{color}">{esc(label)}</text>',
            w,
        )

    def ws_overlay(n, title):
        x = 54 + (n - 1) * 30
        return (
            f'<rect x="{x}" y="18" width="26" height="24" rx="7" fill="{MAUVE}"/>'
            f'<text x="{x + 13}" y="34.4" text-anchor="middle" font-size="11.5" font-weight="700" fill="{CRUST}">{n}</text>'
            f'<text x="228" y="34.4" text-anchor="middle" font-size="10.2" fill="{SUB0}">'
            f'<tspan fill="{MAUVE}">●</tspan>  {title}</text>'
        )

    def code_line(y, n, spans, size=11.2):
        body = ""
        for txt, col, italic, bold in spans:
            attrs = (' font-style="italic"' if italic else '') + (' font-weight="700"' if bold else '')
            body += f'<tspan fill="{col}"{attrs}>{esc(txt)}</tspan>'
        return (f'<text x="30" y="{y}" text-anchor="end" font-size="9.2" fill="{S2}">{n}</text>'
                f'<text x="46" y="{y}" font-size="{size}" xml:space="preserve">{body}</text>')

    if mode == "1":
        # ---- workspace 1: portrait → fastfetch + stack/activity → cava ----
        scene = ws_overlay(1, "~/profile  —  kitty")
        scene += tile(12, 58, 416, 352, active=True)
        scene += wtitle(12, 80, 416, "portrait.ascii", "kitty · zsh")
        scene += f'<line x1="28" y1="92" x2="412" y2="92" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += art_lines(133, 100, 174, 174)
        scene += (f'<text x="28" y="302" font-size="12.6" xml:space="preserve"><tspan fill="{GREEN}">$</tspan>'
                  f'<tspan fill="{PINK}"> whoami</tspan><tspan fill="{TEXT}" font-weight="700"> manmoymondal</tspan></text>'
                  f'<rect class="cur" x="190" y="290.5" width="7" height="13.8" rx="1" fill="{MAUVE}"/>'
                  f'<text x="28" y="328" font-size="11.8" xml:space="preserve"><tspan fill="{GREEN}">$</tspan>'
                  f'<tspan fill="{PINK}"> cat contact.txt</tspan></text>'
                  f'<path d="M24 342.5 V388.8 M24 348.8 H31.5 M24 368.8 H31.5 M24 388.8 H31.5" fill="none" stroke="{S1}" stroke-width="1.15" stroke-linecap="round" stroke-linejoin="round"/>'
                  + app_icon("x", 34, 342.5, 12.6)
                  + app_icon("github", 34, 362.5, 12.6)
                  + app_icon("gmail", 34, 382.5, 12.6)
                  + f'<text x="52" y="353" font-size="10.2" fill="{SKY}">{esc(X_URL)}</text>'
                  f'<text x="52" y="373" font-size="10.2" fill="{BLUE}">{esc(GH)}</text>'
                  f'<text x="52" y="393" font-size="10.2" fill="{MAUVE}">{esc(EMAIL)}</text>')

        scene += '<g transform="translate(0 8)">'
        scene += tile(12, 414, 416, 548)
        scene += wtitle(12, 436, 416, "fastfetch", "catppuccin · mocha", BLUE)
        scene += f'<line x1="28" y1="448" x2="412" y2="448" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += (f'<text x="30" y="472" font-size="13" xml:space="preserve"><tspan fill="{GREEN}">$</tspan>'
                  f'<tspan fill="{PINK}"> fastfetch</tspan></text>'
                  f'<text x="30" y="495" font-size="15.6" font-weight="700" fill="{TEXT}">manmoy<tspan fill="{MAUVE}">@linux</tspan></text>'
                  f'<text x="30" y="514" font-size="12.2" fill="{SUB1}">Backend systems, APIs to the metal.</text>')
        tree_rows = [
            ("role", ROLE, TEXT, False),
            ("focus", "systems · bots · tooling", TEXT, False),
            ("status", "open to internships", GREEN, True),
        ]
        for i, (k, v, col, dot) in enumerate(tree_rows):
            yy = 540 + i * 21
            g = "└─" if i == len(tree_rows) - 1 else "├─"
            scene += (f'<text x="30" y="{yy}" font-size="12.6" fill="{S2}">{g}</text>'
                      f'<text x="48" y="{yy}" font-size="13" fill="{MAUVE}">{k}</text>'
                      f'<text x="112" y="{yy}" font-size="13" fill="{col}">{esc(v)}</text>')
            if dot:
                scene += f'<circle cx="102" cy="{yy - 3.8}" r="2.8" fill="{GREEN}"/>'
        scene += (f'<text x="30" y="608" font-size="9.2" font-weight="700" letter-spacing="1.4" fill="{OVER1}">STACK &amp; FLAGSHIPS</text>'
                  f'<text x="30" y="630" font-size="13" fill="{SUB1}">C · Node.js · Express</text>'
                  f'<text x="30" y="649" font-size="13" fill="{SUB1}">PostgreSQL · Prisma</text>'
                  f'<text x="30" y="672" font-size="13" xml:space="preserve"><tspan fill="{PINK}" font-weight="700">m2m</tspan>'
                  f'<tspan fill="{SUB1}"> interpreter</tspan><tspan fill="{OVER1}"> · C</tspan></text>'
                  f'<text x="30" y="692" font-size="13" xml:space="preserve"><tspan fill="{YELLOW}" font-weight="700">EduCore</tspan>'
                  f'<tspan fill="{SUB1}"> · e-learning platform</tspan></text>')

        scene += f'<line x1="28" y1="710" x2="412" y2="710" stroke="{S0}"/>'
        scene += (f'<text x="28" y="732" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{SUB1}">ACTIVITY</text>'
                  f'<text x="412" y="732" text-anchor="end" font-size="8.6" fill="{OVER1}">daily · {md["label"]}</text>')
        best_lab = f"BEST {md['best_label']}" if md["best"] > 0 else "BEST DAY"
        stat_cells = [
            (str(md["total"]), "THIS MONTH"),
            (str(md["best"]), best_lab),
            (str(md["active"]), "ACTIVE DAYS"),
            (f"{STREAK}d", "STREAK"),
        ]
        cell_w = 384 / len(stat_cells)
        for i, (num, label) in enumerate(stat_cells):
            sx = 28 + i * cell_w
            for k, (gy1, gy2) in enumerate([(747.5, 755.5), (742.5, 755.5), (745.0, 755.5)]):
                lx = sx + 1.5 + k * 2.8
                scene += (f'<line x1="{lx:.1f}" y1="{gy1}" x2="{lx:.1f}" y2="{gy2}" stroke="{MAUVE}" '
                          f'stroke-width="1.6" stroke-linecap="round" stroke-dasharray="1.4 1.9" opacity=".95"/>')
            num_size = 13.8 if len(num) >= 4 else 14.6
            scene += (f'<text x="{sx + 13.5:.1f}" y="753.7" font-size="{num_size}" font-weight="700" fill="{TEXT}">{esc(num)}</text>'
                      f'<text x="{sx:.1f}" y="768.0" font-size="8.6" letter-spacing=".1" fill="{SUB1}">{esc(label)}</text>')

        CH_X0, CH_X1 = 58, 412
        CH_TOP, CH_BOT = 790, 898
        ch_h = CH_BOT - CH_TOP
        ycap = nice_max(md["best"])
        mid_y = (CH_TOP + CH_BOT) / 2
        scene += (f'<line x1="{CH_X0}" y1="{mid_y:.1f}" x2="{CH_X1}" y2="{mid_y:.1f}" stroke="{S0}" stroke-opacity=".65" stroke-dasharray="1.5 3"/>'
                  f'<line x1="{CH_X0}" y1="{CH_TOP}" x2="{CH_X1}" y2="{CH_TOP}" stroke="{S0}" stroke-opacity=".65" stroke-dasharray="1.5 3"/>'
                  f'<line x1="{CH_X0}" y1="{CH_BOT}" x2="{CH_X1}" y2="{CH_BOT}" stroke="{S0}"/>')
        for tick_y, tick_v in [(CH_TOP, ycap), (mid_y, ycap // 2), (CH_BOT, 0)]:
            scene += f'<text x="52" y="{tick_y + 2.8:.1f}" text-anchor="end" font-size="8.0" fill="{OVER1}">{tick_v}</text>'
        last_day = md["last"]
        day_step = (CH_X1 - CH_X0) / last_day
        bw = min(6.2, max(2.8, day_step * 0.62))
        for i in range(last_day):
            day = i + 1
            if day > md["today"]:
                continue
            cx = CH_X0 + (i + 0.5) * day_step
            bx = cx - bw / 2
            v = md["counts"][i]
            if v <= 0:
                scene += f'<rect x="{bx:.1f}" y="{CH_BOT - 1.4:.1f}" width="{bw:.2f}" height="1.4" rx=".7" fill="{S1}" opacity=".85"/>'
                continue
            bh = max(2.6, v / ycap * ch_h)
            fill = "url(#bars)" if (day == md["best_day"] or day == md["today"]) else "url(#dots)"
            scene += f'<rect x="{bx:.1f}" y="{CH_BOT - bh:.1f}" width="{bw:.2f}" height="{bh:.1f}" rx="1.4" fill="{fill}"/>'
        tday = md["today"]
        tcx = CH_X0 + (tday - 0.5) * day_step
        tv = md["counts"][tday - 1] if 1 <= tday <= last_day else 0
        ttop = CH_BOT - (max(2.6, tv / ycap * ch_h) if tv > 0 else 0)
        ty = max(CH_TOP + 9.0, ttop - 11.0)
        scene += (f'<text x="{tcx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="8.4" font-weight="700" fill="{PINK}">Today</text>'
                  f'<path d="M{tcx - 3.4:.1f} {ty + 2.4:.1f} H{tcx + 3.4:.1f} L{tcx:.1f} {ty + 6.8:.1f} Z" fill="{PINK}"/>')
        for d in sorted(set([1, 5, 10, 15, 20, 25, last_day])):
            if d > last_day:
                continue
            cx = CH_X0 + (d - 0.5) * day_step
            tick_col = PINK if d == tday else S2
            scene += f'<text x="{cx:.1f}" y="{CH_BOT + 14}" text-anchor="middle" font-size="8.0" fill="{tick_col}">{d}</text>'
        scene += (f'<text x="28" y="940" font-size="9.6" xml:space="preserve">'
                  f'<tspan fill="{PINK}">●</tspan><tspan fill="{TEXT}" font-weight="700"> {CONTRIB}</tspan>'
                  f'<tspan fill="{OVER1}"> contributions</tspan></text>'
                  f'<text x="412" y="940" text-anchor="end" font-size="9.6" xml:space="preserve">'
                  f'<tspan fill="{BLUE}">●</tspan><tspan fill="{TEXT}" font-weight="700"> {REPOS}</tspan>'
                  f'<tspan fill="{OVER1}"> repositories</tspan></text>')

        np_label = "last played · laut.fm" if np.get("fallback") else "now playing · laut.fm"
        scene += tile(12, 974, 416, 190)
        scene += wtitle(12, 996, 416, "cava", np_label, PINK)
        scene += f'<line x1="28" y1="1008" x2="412" y2="1008" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += (f'<rect x="28" y="1018" width="44" height="44" rx="9" fill="url(#art)"/>'
                  f'<text x="50" y="1047" text-anchor="middle" font-size="20" font-weight="700" fill="{CRUST}">♪</text>'
                  f'<text x="84" y="1036" font-size="14.8" font-weight="700" fill="{TEXT}">{esc(clip(np["title"], 27))}</text>'
                  f'<text x="84" y="1054" font-size="10.4" xml:space="preserve">'
                  f'<tspan fill="{SUB0}">{esc(clip(np["artist"], 25))}</tspan>'
                  f'<tspan fill="{OVER1}">  ·  laut.fm</tspan></text>'
                  f'<text x="412" y="1054" text-anchor="end" font-size="9.4" fill="{OVER1}">vol 62%</text>')
        for i in range(36):
            h = rnd.randint(7, 28)
            scene += (f'<rect class="eq" x="{30 + i * 10.6:.1f}" y="{1096 - h / 2:.1f}" width="4.2" height="{h}" rx="2.1" '
                      f'fill="url(#cava)" opacity=".92" '
                      f'style="animation-duration:{.62 + rnd.random() * .85:.2f}s;animation-delay:-{rnd.random() * 1.6:.2f}s"/>')
        scene += (f'<line x1="28" y1="1126" x2="412" y2="1126" stroke="{S0}" stroke-opacity=".7" stroke-width="2"/>'
                  f'<line x1="28" y1="1126" x2="{28 + np["frac"] * 384:.1f}" y2="1126" stroke="{PINK}" '
                  f'stroke-width="2" stroke-linecap="round"/>'
                  f'<text x="28" y="1144" font-size="9.4" fill="{OVER1}">{np["elapsed"]}</text>'
                  f'<text x="412" y="1144" text-anchor="end" font-size="9.4" fill="{OVER1}">{np["total"]}</text>')
        scene += '</g>'

    elif mode == "2":
        # ---- workspace 2: stack.toml → stack pills → now ----
        toml_lines = build_toml()
        scene = ws_overlay(2, "~/stack  —  stack.toml")
        scene += tile(12, 58, 416, 462, active=True)
        scene += wtitle(12, 80, 416, "stack.toml", "nvim · toml", BLUE)
        scene += f'<line x1="28" y1="92" x2="412" y2="92" stroke="{TEXT}" stroke-opacity=".07"/>'
        for i, spans in enumerate(toml_lines):
            scene += code_line(114 + i * 18.6, i + 1, spans, size=11.0)
        scene += (f'<rect class="cur" x="180" y="459" width="1.9" height="13" fill="{TEXT}"/>'
                  f'<rect x="28" y="482" width="384" height="28" rx="6" fill="{BASE}" stroke="{S0}"/>'
                  f'<rect x="36" y="487" width="56" height="18" rx="4" fill="{GREEN}" fill-opacity=".16"/>'
                  f'<text x="64" y="500" text-anchor="middle" font-size="9.2" font-weight="700" fill="{GREEN}">NORMAL</text>'
                  f'<text x="102" y="500" font-size="9.8" fill="{TEXT}">stack.toml</text>'
                  f'<text x="404" y="500" text-anchor="end" font-size="8.8" fill="{OVER1}">toml · utf-8 · ln 20</text>')

        scene += tile(12, 532, 416, 316)
        scene += wtitle(12, 554, 416, "fastfetch --stack", "catppuccin · mocha", BLUE)
        scene += f'<line x1="28" y1="566" x2="412" y2="566" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += (f'<text x="30" y="596" font-size="20" font-weight="700" letter-spacing="1.2" fill="{TEXT}">TECH STACK</text>'
                  f'<text x="412" y="595" text-anchor="end" font-size="9.6" fill="{OVER1}">{len(LANGS):02d} · {len(FRONTEND):02d} · {len(TOOLS):02d}</text>'
                  f'<line x1="30" y1="608" x2="412" y2="608" stroke="{S0}"/>')
        stack_rows = [
            (632, 642, "LANGUAGES", f"{len(LANGS):02d}", colorize(LANGS, LANG_PALETTE)),
            (690, 700, "FRONTEND", f"{len(FRONTEND):02d}", colorize(FRONTEND, FRONT_PALETTE)),
            (748, 758, "TOOLS", f"{len(TOOLS):02d}", colorize(TOOLS, TOOL_PALETTE)),
        ]
        for ly, py, label, cnt, items in stack_rows:
            scene += (f'<text x="30" y="{ly}" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">{label}</text>'
                      f'<text x="412" y="{ly}" text-anchor="end" font-size="9.4" fill="{SUB1}">{cnt}</text>')
            px = 30
            for lab, col in items:
                sp, w = pill(px, py, lab, col, h=28, size=11.4)
                scene += sp
                px += w + 8
        scene += f'<text x="412" y="814" text-anchor="end" font-size="9.6" fill="{OVER1}">focus · Rust, systems, bots</text>'

        scene += tile(12, 860, 416, 280)
        scene += wtitle(12, 882, 416, "now", "hyprland · 2", PINK)
        scene += f'<line x1="28" y1="894" x2="412" y2="894" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += (f'<text x="30" y="920" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">BUILDING</text>'
                  f'<text x="30" y="948" font-size="18" font-weight="700" fill="{TEXT}">{esc(BUILDING)}</text>'
                  f'<text x="30" y="968" font-size="10.2" fill="{OVER1}">in progress · Rust · bots</text>'
                  f'<line x1="228" y1="908" x2="228" y2="980" stroke="{S0}"/>'
                  f'<text x="246" y="920" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">EXPLORING</text>'
                  f'<text x="246" y="948" font-size="18" font-weight="700" fill="{SKY}">{esc(EXPLORING)}</text>'
                  f'<text x="246" y="968" font-size="10.2" fill="{OVER1}">architecture · scaling</text>'
                  f'<line x1="28" y1="992" x2="412" y2="992" stroke="{S0}"/>'
                  f'<rect x="30" y="1008" width="34" height="34" rx="7" fill="url(#art)"/>'
                  f'<text x="47" y="1032" text-anchor="middle" font-size="14" font-weight="700" fill="{CRUST}">♪</text>'
                  f'<text x="74" y="1024" font-size="12" font-weight="600" fill="{TEXT}">{esc(clip(np["title"], 30))}</text>'
                  f'<text x="74" y="1041" font-size="9.4" fill="{OVER1}">{esc(clip(np["artist"], 28))} · laut.fm</text>')
        for i in range(13):
            h = rnd.randint(5, 22)
            scene += (f'<rect class="eq" x="{292 + i * 9.2:.1f}" y="{1025 - h / 2:.1f}" width="3.8" height="{h}" rx="1.9" '
                      f'fill="url(#cava)" opacity=".9" '
                      f'style="animation-duration:{.65 + rnd.random() * .8:.2f}s;animation-delay:-{rnd.random() * 1.5:.2f}s"/>')

    else:
        # ---- workspace 3: repo list → featured project → other projects ----
        repos_rows, total_repos, original_repos, lang_pills = REPO_DATA
        scene = ws_overlay(3, "~/projects  —  gh")
        scene += tile(12, 58, 416, 470, active=True)
        scene += wtitle(12, 80, 416, "projects", "gh · zsh", YELLOW)
        scene += f'<line x1="28" y1="92" x2="412" y2="92" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += (f'<text x="30" y="118" font-size="11.4" xml:space="preserve"><tspan fill="{GREEN}">$</tspan> '
                  f'<tspan fill="{SUB1}">gh</tspan><tspan fill="{TEXT}"> repo list --limit 10</tspan></text>'
                  f'<text x="46" y="144" font-size="8.8" font-weight="700" letter-spacing="1.1" fill="{OVER1}">NAME</text>'
                  f'<text x="286" y="144" font-size="8.8" font-weight="700" letter-spacing="1.1" fill="{OVER1}">LANG</text>'
                  f'<text x="412" y="144" text-anchor="end" font-size="8.8" font-weight="700" letter-spacing="1.1" fill="{OVER1}">UPDATED</text>'
                  f'<line x1="28" y1="154" x2="412" y2="154" stroke="{S0}"/>')
        for i, (name, lang, upd) in enumerate(repos_rows):
            y = 178 + i * 23.4
            col = LANG_COLORS.get(lang, MAUVE)
            if name == FEATURED:
                scene += f'<rect x="28" y="{y - 13:.1f}" width="384" height="19" rx="5" fill="{MAUVE}" fill-opacity=".11"/>'
            scene += (f'<circle cx="36" cy="{y - 3.6:.1f}" r="2.7" fill="{col}"/>'
                      f'<text x="46" y="{y:.1f}" font-size="10.4" font-weight="{"700" if name == FEATURED else "400"}" fill="{TEXT}">{esc(name)}</text>'
                      f'<text x="286" y="{y - .2:.1f}" font-size="9.4" fill="{col}">{esc(lang)}</text>'
                      f'<text x="412" y="{y - .2:.1f}" text-anchor="end" font-size="9.0" fill="{S2}">{esc(upd)}</text>')
        scene += (f'<line x1="28" y1="404" x2="412" y2="404" stroke="{S0}"/>'
                  f'<text x="30" y="428" font-size="9.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">LANGUAGES</text>')
        px = 30
        for lab, col in lang_pills:
            sp, w = pill(px, 438, lab, col, h=24, size=9.8)
            scene += sp
            px += w + 6
        scene += (f'<text x="30" y="500" font-size="11.4" fill="{GREEN}">$</text>'
                  f'<rect class="cur" x="40" y="488.5" width="7" height="13" rx="1" fill="{MAUVE}"/>'
                  f'<text x="412" y="500" text-anchor="end" font-size="9.2" fill="{OVER1}">{total_repos} public repos · {original_repos} original</text>')

        # EduCore
        scene += tile(12, 540, 416, 252)
        scene += wtitle(12, 562, 416, "EduCore", "featured · public", YELLOW)
        scene += f'<line x1="28" y1="574" x2="412" y2="574" stroke="{TEXT}" stroke-opacity=".07"/>'
        scene += (f'<text x="30" y="606" font-size="24" font-weight="700" fill="{TEXT}">EduCore</text>'
                  f'<text x="412" y="604" text-anchor="end" font-size="16" fill="{BLUE}">↗</text>'
                  f'<text x="30" y="628" font-size="12" fill="{SUB1}">Full-stack learning management platform</text>'
                  f'<text x="30" y="648" font-size="11.4" fill="{SUB0}">Student · Instructor · Admin portals · JWT auth</text>'
                  f'<text x="30" y="666" font-size="11.4" fill="{SUB0}">Express + Prisma + PostgreSQL · video &amp; PDF lessons</text>'
                  f'<text x="30" y="690" font-size="9.2" font-weight="700" letter-spacing="1.4" fill="{OVER1}">STACK</text>')
        for row_y, items in [(698, [("JavaScript", YELLOW), ("Express", GREEN), ("Prisma", MAUVE)]),
                             (728, [("PostgreSQL", BLUE), ("JWT", RED), ("Tailwind", SKY)])]:
            px = 30
            for lab, col in items:
                sp, w = pill(px, row_y, lab, col, h=24, size=10.2)
                scene += sp
                px += w + 6
        scene += f'<text x="30" y="774" font-size="10.6" fill="{BLUE}">↗ github.com/manmoymondal/EduCore</text>'

        # DevTinder / MergeMates
        scene += tile(12, 804, 416, 230)
        scene += wtitle(12, 826, 416, "DevTinder", "public", GREEN)
        scene += f'<line x1="28" y1="838" x2="412" y2="838" stroke="{S0}"/>'
        scene += (f'<text x="30" y="868" font-size="19" font-weight="700" fill="{TEXT}">MergeMates</text>'
                  f'<text x="30" y="890" font-size="10.8" fill="{SUB0}">Matches developers by tech stack</text>'
                  f'<text x="30" y="906" font-size="10.8" fill="{SUB0}">and goals so they can build together.</text>'
                  f'<text x="30" y="928" font-size="9.2" font-weight="700" letter-spacing="1.3" fill="{OVER1}">STACK</text>')
        for row_y, items in [(936, [("Express", GREEN), ("MongoDB", TEAL), ("Redis", RED)]),
                             (964, [("Socket.IO", SKY), ("Razorpay", MAUVE), ("AWS SES", YELLOW)])]:
            px = 30
            for lab, col in items:
                sp, w = pill(px, row_y, lab, col, h=22, size=9.8)
                scene += sp
                px += w + 6
        scene += f'<text x="30" y="1018" font-size="9.8" fill="{BLUE}">↗ github.com/manmoymondal/DevTinder</text>'

        # TgFileToLinkBot
        scene += tile(12, 1046, 416, 136)
        scene += wtitle(12, 1068, 416, "TgFileToLinkBot", "wip", PEACH)
        scene += f'<line x1="28" y1="1080" x2="412" y2="1080" stroke="{S0}"/>'
        scene += (f'<text x="30" y="1104" font-size="15" font-weight="700" fill="{TEXT}">TgFileToLinkBot</text>'
                  f'<text x="30" y="1122" font-size="10.2" fill="{SUB0}">Telegram bot that turns files into shareable links.</text>')
        px = 30
        for lab, col in [("Rust", PEACH), ("systems", SKY), ("bots", GREEN)]:
            sp, w = pill(px, 1132, lab, col, h=22, size=9.8)
            scene += sp
            px += w + 6
        scene += f'<text x="412" y="1172" text-anchor="end" font-size="9.2" fill="{OVER1}">bot online · waiting for files</text>'

    ws_base = ""
    for i in range(3):
        x = 54 + i * 30
        ws_base += f'<text x="{x + 13}" y="34.4" text-anchor="middle" font-size="11" fill="{SUB0}">{i + 1}</text>'

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{MONO}" font-size="13">
<defs>
  <linearGradient id="wall" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0b0b14"/><stop offset=".5" stop-color="#151522"/><stop offset="1" stop-color="#1b1b2c"/></linearGradient>
  <radialGradient id="gMauve"><stop offset="0" stop-color="{MAUVE}" stop-opacity=".30"/><stop offset="1" stop-color="{MAUVE}" stop-opacity="0"/></radialGradient>
  <radialGradient id="gBlue"><stop offset="0" stop-color="{BLUE}" stop-opacity=".24"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>
  <radialGradient id="gPink"><stop offset="0" stop-color="{PINK}" stop-opacity=".18"/><stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>
  <radialGradient id="gTeal"><stop offset="0" stop-color="{TEAL}" stop-opacity=".14"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></radialGradient>
  <linearGradient id="focus" x1="12" y1="58" x2="428" y2="560" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{MAUVE}"/><stop offset=".45" stop-color="{PINK}"/><stop offset=".75" stop-color="{BLUE}"/><stop offset="1" stop-color="{TEAL}"/></linearGradient>
  <linearGradient id="cava" x1="30" y1="0" x2="412" y2="0" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{PINK}"/><stop offset=".38" stop-color="{MAUVE}"/><stop offset=".72" stop-color="{BLUE}"/><stop offset="1" stop-color="{SKY}"/></linearGradient>
  <linearGradient id="bars" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{MAUVE}"/><stop offset=".55" stop-color="{PINK}"/><stop offset="1" stop-color="{LAVENDER}"/></linearGradient>
  <pattern id="dots" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="{MAUVE}" fill-opacity=".26"/><circle cx=".7" cy=".7" r=".55" fill="{PINK}" fill-opacity=".95"/></pattern>
  <linearGradient id="logo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MAUVE}"/><stop offset=".55" stop-color="{PINK}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
  <linearGradient id="art" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{PINK}"/><stop offset=".5" stop-color="{MAUVE}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
  <linearGradient id="portraitInk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{MAUVE}"/><stop offset="1" stop-color="{LAVENDER}"/></linearGradient>
  <pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse"><path d="M34 0H0V34" fill="none" stroke="{TEXT}" stroke-opacity=".035"/></pattern>
  <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>
  <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <style>{STATIC_CSS}</style>
</defs>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#wall)"/>
  <circle cx="60" cy="120" r="260" fill="url(#gMauve)"/>
  <circle cx="400" cy="360" r="300" fill="url(#gBlue)"/>
  <circle cx="380" cy="1020" r="260" fill="url(#gPink)"/>
  <circle cx="40" cy="1120" r="240" fill="url(#gTeal)"/>
  <rect width="{W}" height="{H}" fill="url(#grid)"/>

  <rect x="12" y="16" width="416" height="36" rx="11" fill="#000" opacity=".35"/>
  <rect x="12" y="12" width="416" height="36" rx="11" fill="{CRUST}" fill-opacity=".92" stroke="{S0}"/>
  <rect x="22" y="19" width="22" height="22" rx="7" fill="url(#logo)"/>
  <path d="M33 24 L38 29 L33 34 L28 29 Z" fill="{CRUST}" opacity=".8"/>
  {ws_base}
  <line x1="148" y1="20" x2="148" y2="40" stroke="{S0}"/>
  <text x="418" y="34.4" text-anchor="end" font-size="10.2" font-weight="700" fill="{TEXT}">{time_txt}</text>

  {scene}

  <text x="220" y="1202" text-anchor="middle" font-size="9.4" letter-spacing="2.2" fill="{S2}">BUILDING THINGS FOR THE TERMINAL</text>
</g>
</svg>'''
    return svg


def output_paths():
    """desktop.svg (auto-cycling) + desktop-N.svg (wide) + desktop-mobile-N.svg (stacked vertical)."""
    base, ext = os.path.splitext(OUT)
    return {
        "cycle": OUT,
        "1": f"{base}-1{ext}", "2": f"{base}-2{ext}", "3": f"{base}-3{ext}",
        "mobile-1": f"{base}-mobile-1{ext}",
        "mobile-2": f"{base}-mobile-2{ext}",
        "mobile-3": f"{base}-mobile-3{ext}",
    }


if __name__ == "__main__":
    refresh()
    paths = output_paths()
    out_dir = os.path.dirname(OUT)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    for mode, path in paths.items():
        svg = build_mobile(mode[-1]) if mode.startswith("mobile-") else build(mode)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(f"wrote {path} ({len(svg)} bytes)")
    print(f"{CONTRIB} contributions · {STREAK} day streak · {REPOS} repos — workspaces 1/2/3 auto-cycle in {OUT}")
