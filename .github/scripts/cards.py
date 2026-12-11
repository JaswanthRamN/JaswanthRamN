"""Build GitHub stats and top-language SVG cards from the GitHub API."""
import json, os, sys, urllib.request
from html import escape

USER = os.environ["GH_USER"]
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = sys.argv[1] if len(sys.argv) > 1 else "dist"

def api(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"bearer {TOKEN}", "User-Agent": USER})
    with urllib.request.urlopen(req) as r:
        return json.load(r)

repos, page = [], 1
while True:
    batch = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
    repos += batch
    if len(batch) < 100: break
    page += 1
own = [r for r in repos if not r["fork"]]
stars = sum(r["stargazers_count"] for r in own)
SKIP = {"Jupyter Notebook", "Wolfram Language", "Roff", "Makefile", "Procfile", "Batchfile"}
langs = {}
for r in own:
    if r["archived"]: continue
    for k, v in api(r["languages_url"]).items():
        if k in SKIP: continue
        langs[k] = langs.get(k, 0) + v
user = api(f"https://api.github.com/users/{USER}")
q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}", "variables": {"u": USER}}
contrib = api("https://api.github.com/graphql", json.dumps(q).encode())["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]

BG, BORDER, TITLE, TEXT, MUTED = "#0d1117", "#30363d", "#2f81f7", "#e6edf3", "#8b949e"
FONT = "font-family:'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif"

def card(w, h, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">'
            f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="6" fill="{BG}" stroke="{BORDER}"/>'
            f'<text x="24" y="36" fill="{TITLE}" style="{FONT};font-size:18px;font-weight:600">{escape(title)}</text>{body}</svg>')

active = [r for r in own if not r["archived"]]
rows = [("Contributions (last year)", contrib), ("Public projects", len(active)), ("Languages used", len(langs))]
body = "".join(f'<text x="24" y="{80+i*32}" fill="{MUTED}" style="{FONT};font-size:14px">{escape(k)}</text>'
               f'<text x="356" y="{80+i*32}" text-anchor="end" fill="{TEXT}" style="{FONT};font-size:14px;font-weight:600">{v:,}</text>'
               for i, (k, v) in enumerate(rows))
os.makedirs(OUT, exist_ok=True)
open(f"{OUT}/stats.svg", "w").write(card(380, 180, "GitHub at a glance", body))

COLORS = {"Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "HTML": "#e34c26",
          "CSS": "#663399", "SQL": "#e38c00", "PLpgSQL": "#336790", "TSQL": "#e38c00", "Shell": "#89e051", "R": "#198CE7",
          "Dockerfile": "#384d54", "Java": "#b07219", "C++": "#f34b7d", "C": "#555555", "Jinja": "#a52a22"}
total = sum(langs.values()) or 1
top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
bar, x = "", 24.0
for k, v in top:
    w = 332 * v / total
    bar += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="8" fill="{COLORS.get(k, "#8b949e")}"/>'
    x += w
bar = f'<clipPath id="c"><rect x="24" y="52" width="332" height="8" rx="4"/></clipPath><g clip-path="url(#c)"><rect x="24" y="52" width="332" height="8" fill="{BORDER}"/>{bar}</g>'
items = ""
for i, (k, v) in enumerate(top):
    cx, cy = 24 + (i % 2) * 170, 90 + (i // 2) * 28
    items += (f'<circle cx="{cx+5}" cy="{cy-5}" r="5" fill="{COLORS.get(k, "#8b949e")}"/>'
              f'<text x="{cx+16}" y="{cy}" fill="{TEXT}" style="{FONT};font-size:13px">{escape(k)} '
              f'<tspan fill="{MUTED}">{100*v/total:.1f}%</tspan></text>')
open(f"{OUT}/top-langs.svg", "w").write(card(380, 180, "Most used languages", bar + items))
print("contrib", contrib, "repos", len(own), "stars", stars, "langs", top)
