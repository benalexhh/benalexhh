import json
import math
import os
import urllib.request
from collections import Counter

USERNAME = os.environ.get("GITHUB_USERNAME", "benalexhh")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS_DIR = "assets"
os.makedirs(ASSETS_DIR, exist_ok=True)

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "card": "#161b22",
        "border": "#30363d",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "accent": "#58a6ff",
        "grid": "#21262d",
        "colors": ["#58a6ff", "#a371f7", "#3fb950", "#f78166", "#d29922", "#39c5cf"],
    },
    "light": {
        "bg": "#ffffff",
        "card": "#f6f8fa",
        "border": "#d0d7de",
        "text": "#1f2328",
        "muted": "#656d76",
        "accent": "#0969da",
        "grid": "#eaeef2",
        "colors": ["#0969da", "#8250df", "#1a7f37", "#cf222e", "#9a6700", "#0a84ff"],
    },
}


def api_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_data():
    user = api_get(f"https://api.github.com/users/{USERNAME}")
    repos = []
    page = 1
    while True:
        batch = api_get(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&page={page}&sort=updated"
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return user, repos


def write_svg(filename, content):
    with open(os.path.join(ASSETS_DIR, filename), "w", encoding="utf-8") as f:
        f.write(content)


def build_stats_svg(user, repos, theme_name, t):
    total_repos = len(repos)
    original_repos = sum(1 for r in repos if not r.get("fork"))
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    followers = user.get("followers", 0)

    cards = [
        ("PUBLIC REPOS", str(total_repos), t["colors"][0]),
        ("ORIGINAL", str(original_repos), t["colors"][1]),
        ("TOTAL STARS", str(total_stars), t["colors"][2]),
        ("FOLLOWERS", str(followers), t["colors"][3]),
    ]

    blocks = []
    for i, (label, val, col) in enumerate(cards):
        x = 24 + i * 204
        delay = i * 0.12
        blocks.append(f"""
        <g transform="translate({x}, 20)" class="fade" style="animation-delay:{delay}s">
          <rect width="188" height="86" rx="12" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
          <rect x="0" y="0" width="188" height="4" rx="2" fill="{col}"/>
          <text x="16" y="34" fill="{t['muted']}" font-size="11" font-weight="600" letter-spacing="1">{label}</text>
          <text x="16" y="68" fill="{t['text']}" font-size="28" font-weight="700">{val}</text>
        </g>""")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 126" width="100%">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .fade {{ opacity: 0; animation: fadeIn 0.8s ease forwards; }}
    @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: translateY(0); }} }}
  </style>
  <rect width="850" height="126" rx="16" fill="{t['bg']}"/>
  {''.join(blocks)}
</svg>"""
    write_svg(f"stats-{theme_name}.svg", svg)


def build_planet_svg(repos, theme_name, t):
    cx, cy = 425, 160
    r_planet = 85

    # Orbit-Ringe
    rings = ""
    for idx, (rx, ry, rot, dur) in enumerate([
        (170, 52, -16, "18s"),
        (225, 68, 12, "26s"),
        (285, 84, -8, "34s"),
    ]):
        rings += f"""
        <ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none"
          stroke="{t['border']}" stroke-width="1.2" stroke-dasharray="5 6"
          transform="rotate({rot} {cx} {cy})"/>"""

    # Punkte auf dem Planeten & in den Orbits (1 Punkt pro Repo, max 45)
    dots = []
    sample = repos[:45]
    n = max(len(sample), 1)
    for i, repo in enumerate(sample):
        col = t["colors"][i % len(t["colors"])]
        # Fibonacci-Verteilung auf der Kugel
        phi = math.acos(1 - 2 * (i + 0.5) / n)
        theta = math.pi * (1 + 5**0.5) * i
        x = cx + r_planet * math.sin(phi) * math.cos(theta)
        y = cy + r_planet * math.cos(phi)
        rad = 3.2 if not repo.get("fork") else 2.2
        dur = 3.5 + (i % 5) * 0.7
        dots.append(f"""
        <circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{col}">
          <animate attributeName="opacity" values="0.35;1;0.35" dur="{dur:.1f}s" repeatCount="indefinite"/>
        </circle>""")

    # Animierte Satelliten auf den Orbits
    satellites = ""
    for i in range(min(6, max(1, len(repos)))):
        rx = 170 + (i % 3) * 55
        ry = 52 + (i % 3) * 16
        rot = [-16, 12, -8][i % 3]
        col = t["colors"][i % len(t["colors"])]
        dur = 10 + i * 3
        path_d = f"M {cx - rx},{cy} a {rx},{ry} 0 1,0 {rx*2},0 a {rx},{ry} 0 1,0 -{rx*2},0"
        satellites += f"""
        <g transform="rotate({rot} {cx} {cy})">
          <circle r="4.5" fill="{col}">
            <animateMotion dur="{dur}s" repeatCount="indefinite" path="{path_d}"/>
          </circle>
        </g>"""

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 320" width="100%">
  <defs>
    <radialGradient id="planetGrad-{theme_name}" cx="35%" cy="35%" r="65%">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="{t['card']}" stop-opacity="0.95"/>
    </radialGradient>
  </defs>
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .spin {{ transform-origin: {cx}px {cy}px; animation: spin 28s linear infinite; }}
    @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
  </style>
  <rect width="850" height="320" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="34" fill="{t['text']}" font-size="15" font-weight="700">Repository Orbit</text>
  <text x="24" y="54" fill="{t['muted']}" font-size="12">{len(repos)} repositories mapped in 3D space</text>
  {rings}
  <circle cx="{cx}" cy="{cy}" r="{r_planet}" fill="url(#planetGrad-{theme_name})" stroke="{t['accent']}" stroke-opacity="0.4" stroke-width="1.5"/>
  <g class="spin">
    {''.join(dots)}
  </g>
  {satellites}
</svg>"""
    write_svg(f"planet-{theme_name}.svg", svg)


def build_city_svg(repos, theme_name, t):
    # Isometrische Türme für bis zu 24 Repos
    sample = sorted(repos, key=lambda r: (r.get("stargazers_count", 0), r.get("size", 0)), reverse=True)[:24]
    if not sample:
        sample = [{"name": "benalexhh", "size": 100, "stargazers_count": 1}]

    max_score = max((r.get("stargazers_count", 0) * 50 + r.get("size", 10)) for r in sample) or 1
    towers = []
    cols = 6
    origin_x, origin_y = 425, 115

    for idx, repo in enumerate(sample):
        gx = idx % cols
        gy = idx // cols
        iso_x = origin_x + (gx - gy) * 38
        iso_y = origin_y + (gx + gy) * 20
        score = repo.get("stargazers_count", 0) * 50 + repo.get("size", 10)
        h = 18 + int((score / max_score) * 90)
        col = t["colors"][idx % len(t["colors"])]

        # Isometrischer Quader (Top, Left, Right)
        top = f"{iso_x},{iso_y - h} {iso_x + 18},{iso_y - h + 9} {iso_x},{iso_y - h + 18} {iso_x - 18},{iso_y - h + 9}"
        left = f"{iso_x - 18},{iso_y - h + 9} {iso_x},{iso_y - h + 18} {iso_x},{iso_y + 18} {iso_x - 18},{iso_y + 9}"
        right = f"{iso_x},{iso_y - h + 18} {iso_x + 18},{iso_y - h + 9} {iso_x + 18},{iso_y + 9} {iso_x},{iso_y + 18}"
        delay = idx * 0.05

        towers.append(f"""
        <g class="rise" style="animation-delay:{delay:.2f}s">
          <polygon points="{left}" fill="{col}" fill-opacity="0.72"/>
          <polygon points="{right}" fill="{col}" fill-opacity="0.45"/>
          <polygon points="{top}" fill="{col}" fill-opacity="0.95"/>
        </g>""")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 320" width="100%">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .rise {{ opacity: 0; animation: riseUp 0.7s ease forwards; }}
    @keyframes riseUp {{ from {{ opacity: 0; transform: translateY(14px); }} to {{ opacity: 1; transform: translateY(0); }} }}
  </style>
  <rect width="850" height="320" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="34" fill="{t['text']}" font-size="15" font-weight="700">Isometric Repository City</text>
  <text x="24" y="54" fill="{t['muted']}" font-size="12">One tower per repository — height reflects stars &amp; size</text>
  {''.join(towers)}
</svg>"""
    write_svg(f"city-{theme_name}.svg", svg)


def build_languages_svg(repos, theme_name, t):
    langs = Counter(r.get("language") for r in repos if r.get("language"))
    top = langs.most_common(6)
    total = sum(v for _, v in top) or 1

    cx, cy, radius = 190, 150, 72
    circumference = 2 * math.pi * radius
    offset = 0
    slices = []
    legend = []

    for i, (lang, count) in enumerate(top):
        frac = count / total
        dash = frac * circumference
        col = t["colors"][i % len(t["colors"])]
        slices.append(f"""
        <circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{col}" stroke-width="26"
          stroke-dasharray="{dash:.2f} {circumference:.2f}" stroke-dashoffset="-{offset:.2f}"
          transform="rotate(-90 {cx} {cy})"/>""")
        offset += dash

        ly = 82 + i * 28
        pct = frac * 100
        legend.append(f"""
        <g transform="translate(360, {ly})">
          <rect width="12" height="12" rx="3" fill="{col}"/>
          <text x="22" y="11" fill="{t['text']}" font-size="13" font-weight="600">{lang}</text>
          <text x="210" y="11" fill="{t['muted']}" font-size="13" text-anchor="end">{pct:.1f}% ({count})</text>
        </g>""")

    if not top:
        legend.append(f'<text x="360" y="140" fill="{t["muted"]}" font-size="13">No language data yet</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 280" width="100%">
  <style>
    text {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .donut {{ transform-origin: {cx}px {cy}px; animation: slowSpin 30s linear infinite; }}
    @keyframes slowSpin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
  </style>
  <rect width="850" height="280" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
  <text x="24" y="34" fill="{t['text']}" font-size="15" font-weight="700">Primary Languages</text>
  <g class="donut">
    <circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{t['grid']}" stroke-width="26"/>
    {''.join(slices)}
  </g>
  <text x="{cx}" y="{cy + 6}" fill="{t['text']}" font-size="18" font-weight="700" text-anchor="middle">{len(top)} Langs</text>
  {''.join(legend)}
</svg>"""
    write_svg(f"languages-{theme_name}.svg", svg)


def main():
    user, repos = fetch_data()
    for name, theme in THEMES.items():
        build_stats_svg(user, repos, name, theme)
        build_planet_svg(repos, name, theme)
        build_city_svg(repos, name, theme)
        build_languages_svg(repos, name, theme)
    print(f"Generated SVGs for {USERNAME} ({len(repos)} repos).")


if __name__ == "__main__":
    main()
