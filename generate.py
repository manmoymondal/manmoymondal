#!/usr/bin/env python3
"""Generates images/desktop.svg — Hyprland rice profile card with three workspaces.

The card auto-cycles Workspace 1 (interface) → 2 (tech stack) → 3 (projects) every 6s
using pure CSS. Live clock, GitHub contributions/streak, avatar braille-dot portrait and repo
list are refreshed on every run. Drop-in replacement for the old generate.py.
"""
import calendar, io, json, os, random, urllib.request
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
GH = f"github.com/{USER}"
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
FALLBACK_ART = """\
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣀⡀⠄⠀⠀⣀⣀⣀⡀⠀⡀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣀⣤⣼⣿⣷⣧⣿⣿⣿⣿⣿⣿⣧⣬⣵⣽⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡎⣰⣫⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣦⣤⢀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠈⢠⡀⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣾⡥⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⣴⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣤⣀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠠⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⡍⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⢀⣠⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⢦⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⡀⠰⢀⣮⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡄⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠁⢸⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡇⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠐⠒⢿⠭⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣆⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡱⢽⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣟⠃⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠐⠂⢻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⢻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⠁⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠔⣉⣾⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣻⠄⣠⢰⠄⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠉⠏⢾⣻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⡆⡣⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⢱⣯⣭⣿⣿⡏⣿⢟⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣟⣛⣿⣿⣯⣍⠂⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠔⠁⠀⠈⠙⢿⣦⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣟⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣤⡀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠒⣻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣟⣯⡭⠙⠻⢿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⠀⠀⠀⠀⢌⠙⣦⣀⣀⣴⣶⣶⣤⣄⣤⢺⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣿⣟⡚⢆⡻⣿⣿⣿⣿⢿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⣀⡀⢀⣠⣾⣿⣫⣶⣷⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣾⣿⣿⣷⣮⣻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⠈⢉⣷⢿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⣴⡾⠗⣿⣿⣿⣿⣽⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⣿⢓⢸⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣷⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⣟⣷⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣽⣿⣿⡻⣿⣿⣿⣿⣿⣿⣿⣿⣿
⡶⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿
"""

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


ART = FALLBACK_ART.splitlines()
REPO_DATA = None


def esc(s):
    return _esc(str(s))


def streak_label(n):
    return f"{n} day" if n == 1 else f"{n} days"


def now():
    n = datetime.now(ZoneInfo(TZ))
    return {"clock": n.strftime("%a %d %b · %H:%M"), "date": n.strftime("%d %b"), "time": n.strftime("%H:%M")}


def art_lines(x, y0, line_h, size, fill, attrs=""):
    """Place the 50x27 braille-dot portrait. y0 is the first row's baseline."""
    out = []
    for i, line in enumerate(ART):
        if not line.strip():
            continue
        out.append(
            f'<text x="{x}" y="{y0 + i * line_h:.1f}" xml:space="preserve" '
            f'font-size="{size}" fill="{fill}" {attrs}>{esc(line)}</text>'
        )
    return "".join(out)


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
                "elapsed": "01:24", "total": "03:00", "frac": 0.47}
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
        }
    except Exception as e:
        print("now-playing fallback:", e)
        return fallback


def ascii_art(cols=50, rows=27):
    """50x27 braille-dot portrait generated from the live GitHub avatar."""
    try:
        from PIL import Image, ImageOps, ImageFilter
        raw = urllib.request.urlopen(f"https://github.com/{USER}.png?size=400", timeout=20).read()
        im = Image.open(io.BytesIO(raw)).convert("L")
    except Exception as e:
        print("avatar fallback:", e)
        return FALLBACK_ART.splitlines()
    im = ImageOps.autocontrast(im, cutoff=2).filter(ImageFilter.UnsharpMask(2, 120, 3))
    px = im.resize((cols * 2, rows * 4), Image.LANCZOS).load()
    dot_bits = {(0, 0): 0x01, (0, 1): 0x02, (0, 2): 0x04, (0, 3): 0x40,
                (1, 0): 0x08, (1, 1): 0x10, (1, 2): 0x20, (1, 3): 0x80}
    lines = []
    for cy in range(rows):
        line = []
        for cx in range(cols):
            bits = 0
            for dx in range(2):
                for dy in range(4):
                    v = px[cx * 2 + dx, cy * 4 + dy] / 255
                    v = max(0.0, min(1.0, (v - 0.5) * 1.25 + 0.5)) ** 1.1
                    if 1 - v > 0.42:
                        bits |= dot_bits[(dx, dy)]
            line.append(chr(0x2800 + bits))
        lines.append("".join(line).rstrip())
    return lines

# Catppuccin Mocha
CRUST, MANTLE, BASE = "#11111b", "#181825", "#1e1e2e"
S0, S1, S2 = "#313244", "#45475a", "#585b70"
TEXT, SUB1, SUB0, OVER1 = "#cdd6f4", "#bac2de", "#a6adc8", "#7f849c"
MAUVE, PINK, BLUE, SKY = "#cba6f7", "#f5c2e7", "#89b4fa", "#89dceb"
GREEN, YELLOW, PEACH, RED = "#a6e3a1", "#f9e2af", "#fab387", "#f38ba8"
TEAL, LAVENDER, ROSEWATER = "#94e2d5", "#b4befe", "#f5e0dc"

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
    global CONTRIB, STREAK, REPOS, WEEKS, DAYS, ART, REPO_DATA
    CONTRIB, STREAK, WEEKS, DAYS = stats()
    ART = ascii_art()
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
        parts = []
        for n, label in [(1, "interface"), (2, "tech stack"), (3, "projects")]:
            if n == active:
                parts.append(f'<tspan font-weight="700" fill="{MAUVE}">{n}</tspan><tspan font-weight="600" fill="{TEXT}"> {label}</tspan>')
            else:
                parts.append(f'<tspan fill="{S2}">{n}</tspan><tspan fill="{OVER1}"> {label}</tspan>')
        return (f'<text x="500" y="608" text-anchor="middle" font-size="10.2" letter-spacing=".6" xml:space="preserve">'
                + f'<tspan fill="{S2}">   ·   </tspan>'.join(parts) + '</text>')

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
    scene1 += art_lines(38, 140, 11.6, 10.6, "url(#ag)")
    scene1 += (f'<text x="38" y="488" font-size="11.6"><tspan fill="{GREEN}">$</tspan>'
               f'<tspan fill="{PINK}"> whoami</tspan><tspan x="110" fill="{TEXT}" font-weight="700">manmoymondal</tspan></text>'
               f'<rect class="cur" x="198" y="476.6" width="7" height="13" rx="1" fill="{MAUVE}"/>')
    scene1 += (f'<text x="38" y="512" font-size="11.6"><tspan fill="{GREEN}">$</tspan>'
               f'<tspan fill="{PINK}"> cat contact.txt</tspan></text>'
               f'<text x="38" y="531" font-size="10.2" xml:space="preserve">'
               f'<tspan fill="{BLUE}">{esc(GH)}</tspan><tspan fill="{S2}">  ·  </tspan>'
               f'<tspan fill="{MAUVE}">{esc(EMAIL)}</tspan></text>')

    # fastfetch tile — "Recruiter pack": positioning, status, live daily activity graph
    scene1 += tile(402, 62, 584, 300)
    scene1 += wtitle(402, 86, 584, "fastfetch", "catppuccin · mocha", BLUE)
    scene1 += f'<line x1="418" y1="98" x2="970" y2="98" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene1 += (f'<text x="426" y="117" font-size="10.8"><tspan fill="{GREEN}">$</tspan>'
               f'<tspan fill="{PINK}"> fastfetch</tspan></text>'
               f'<text x="426" y="140" font-size="12.6" font-weight="700" fill="{TEXT}">manmoy<tspan fill="{MAUVE}">@linux</tspan></text>'
               f'<text x="426" y="157" font-size="9.6" fill="{SUB0}">Backend systems, from APIs down to the metal.</text>')
    tree_rows = [
        ("role", ROLE, TEXT, False),
        ("focus", "backend systems · bots · tooling", TEXT, False),
        ("status", "open to internships", GREEN, True),
    ]
    for i, (k, v, col, dot) in enumerate(tree_rows):
        yy = 184 + i * 21
        g = "└─" if i == len(tree_rows) - 1 else "├─"
        scene1 += (f'<text x="428" y="{yy}" font-size="10" fill="{S1}">{g}</text>'
                   f'<text x="446" y="{yy}" font-size="9.4" fill="{MAUVE}">{k}</text>'
                   f'<text x="510" y="{yy}" font-size="9.3" fill="{col}">{esc(v)}</text>')
        if dot:
            scene1 += f'<circle cx="500" cy="{yy - 3.4}" r="2.6" fill="{GREEN}"/>'

    # activity graph — daily current-month bars, dotted history + solid peak/today
    RX, RW, CH_X0, CH_X1 = 716, 246, 736, 962
    CH_TOP, CH_BOT = 178, 308
    ch_h = CH_BOT - CH_TOP
    md = month_summary(DAYS)
    ycap = nice_max(md["best"])
    scene1 += f'<line x1="700" y1="108" x2="700" y2="344" stroke="{S0}"/>'
    scene1 += (f'<text x="{RX}" y="118" font-size="8.4" font-weight="700" letter-spacing="1.4" fill="{OVER1}">ACTIVITY</text>'
               f'<text x="962" y="118" text-anchor="end" font-size="7.8" fill="{S2}">daily · {md["label"]}</text>')

    best_lab = f"BEST {md['best_label']}" if md["best"] > 0 else "BEST DAY"
    stat_cells = [
        (str(md["total"]), "THIS MONTH"),
        (str(md["best"]), best_lab),
        (f"{md['avg']:.1f}", "DAILY AVG"),
        (str(md["active"]), "ACTIVE DAYS"),
        (f"{STREAK}d", "STREAK"),
    ]
    cell_w = RW / len(stat_cells)
    for i, (num, label) in enumerate(stat_cells):
        sx = RX + i * cell_w
        for k, (gy1, gy2) in enumerate([(141.5, 149.0), (136.8, 149.0), (139.4, 149.0)]):
            lx = sx + 1.3 + k * 2.7
            scene1 += (f'<line x1="{lx:.1f}" y1="{gy1}" x2="{lx:.1f}" y2="{gy2}" stroke="{MAUVE}" '
                       f'stroke-width="1.5" stroke-linecap="round" stroke-dasharray="1.4 1.9" opacity=".95"/>')
        num_size = 11.6 if len(num) >= 4 else 12.6
        scene1 += (f'<text x="{sx + 12.5:.1f}" y="146.2" font-size="{num_size}" font-weight="700" fill="{TEXT}">{esc(num)}</text>'
                   f'<text x="{sx:.1f}" y="159.0" font-size="6.4" letter-spacing=".2" fill="{OVER1}">{esc(label)}</text>')

    # chart axes + bars
    mid_y = (CH_TOP + CH_BOT) / 2
    scene1 += (f'<line x1="{CH_X0}" y1="{mid_y:.1f}" x2="{CH_X1}" y2="{mid_y:.1f}" '
               f'stroke="{S0}" stroke-opacity=".65" stroke-dasharray="1.5 3"/>'
               f'<line x1="{CH_X0}" y1="{CH_TOP}" x2="{CH_X1}" y2="{CH_TOP}" stroke="{S0}" stroke-opacity=".65" stroke-dasharray="1.5 3"/>'
               f'<line x1="{CH_X0}" y1="{CH_BOT}" x2="{CH_X1}" y2="{CH_BOT}" stroke="{S0}"/>')
    for tick_y, tick_v in [(CH_TOP, ycap), (mid_y, ycap // 2), (CH_BOT, 0)]:
        scene1 += f'<text x="731" y="{tick_y + 2.2:.1f}" text-anchor="end" font-size="6.2" fill="{OVER1}">{tick_v}</text>'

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
    scene1 += (f'<text x="{tcx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="6.8" font-weight="700" fill="{PINK}">Today</text>'
               f'<path d="M{tcx - 3.1:.1f} {ty + 2.2:.1f} H{tcx + 3.1:.1f} L{tcx:.1f} {ty + 6.2:.1f} Z" fill="{PINK}"/>')

    # x-axis ticks
    for d in sorted(set([1, 5, 10, 15, 20, 25, last_day])):
        if d > last_day:
            continue
        cx = CH_X0 + (d - 0.5) * day_step
        tick_col = PINK if d == tday else S2
        scene1 += f'<text x="{cx:.1f}" y="{CH_BOT + 12.4}" text-anchor="middle" font-size="6.2" fill="{tick_col}">{d}</text>'

    # footer keeps the live last-year contributions + repository totals visible
    scene1 += (f'<text x="{RX}" y="342" font-size="8.2" xml:space="preserve">'
               f'<tspan fill="{PINK}">●</tspan><tspan fill="{TEXT}" font-weight="700"> {CONTRIB}</tspan>'
               f'<tspan fill="{OVER1}"> contributions</tspan></text>'
               f'<text x="962" y="342" text-anchor="end" font-size="8.2" xml:space="preserve">'
               f'<tspan fill="{BLUE}">●</tspan><tspan fill="{TEXT}" font-weight="700"> {REPOS}</tspan>'
               f'<tspan fill="{OVER1}"> repositories</tspan></text>')

    scene1 += tile(402, 372, 584, 194)
    scene1 += wtitle(402, 396, 584, "cava", "now playing · laut.fm", PINK)
    scene1 += f'<line x1="418" y1="406" x2="970" y2="406" stroke="{TEXT}" stroke-opacity=".07"/>'
    scene1 += (f'<rect x="424" y="414" width="50" height="50" rx="10" fill="url(#art)"/>'
               f'<text x="449" y="450" text-anchor="middle" font-size="22" font-weight="700" fill="{CRUST}">♪</text>'
               f'<text x="488" y="436" font-size="17.5" font-weight="700" fill="{TEXT}">{esc(clip(np["title"], 38))}</text>'
               f'<text x="488" y="454" font-size="10.6" xml:space="preserve">'
               f'<tspan fill="{SUB0}">{esc(clip(np["artist"], 34))}</tspan>'
               f'<tspan fill="{OVER1}">  ·  laut.fm</tspan></text>'
               f'<text x="962" y="454" text-anchor="end" font-size="9.5" fill="{OVER1}">vol 62%</text>'
               f'<text x="424" y="554" font-size="9" fill="{S2}">{np["elapsed"]}</text>'
               f'<text x="962" y="554" text-anchor="end" font-size="9" fill="{S2}">{np["total"]}</text>')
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


def output_paths():
    """desktop.svg (auto-cycling) + desktop-1/2/3.svg (static workspaces, used by README <details> tabs)."""
    base, ext = os.path.splitext(OUT)
    return {"cycle": OUT, "1": f"{base}-1{ext}", "2": f"{base}-2{ext}", "3": f"{base}-3{ext}"}


if __name__ == "__main__":
    refresh()
    paths = output_paths()
    out_dir = os.path.dirname(OUT)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    for mode, path in paths.items():
        svg = build(mode)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(f"wrote {path} ({len(svg)} bytes)")
    print(f"{CONTRIB} contributions · {STREAK} day streak · {REPOS} repos — workspaces 1/2/3 auto-cycle in {OUT}")
