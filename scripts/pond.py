"""Draw the last year of GitHub contributions as a pond.

Each day with contributions is a lily pad (bigger pad, busier day) and a frog
hops from one to the next. Standard library only.

    GITHUB_TOKEN=... python scripts/pond.py zedevo dist/pond.svg
"""
import json
import math
import os
import sys
import urllib.request

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount } } } } } }"""

CELL, LEFT, TOP, WIDTH, HEIGHT = 21, 44, 74, 1200, 252
MAX_HOPS = 40  # keeps the loop watchable in a busy year


def fetch(login):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "frog-pond"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def pad(x, y, r, turn):
    a, b = math.radians(turn), math.radians(turn + 38)
    edge = f"M{x} {y}L{x + r * math.cos(b):.1f} {y + r * math.sin(b):.1f}A{r} {r} 0 1 1 {x + r * math.cos(a):.1f} {y + r * math.sin(a):.1f}Z"
    return (f'<path d="{edge}" fill="#0b1c66" transform="translate(0 4)"/><path d="{edge}" fill="#5fbf36"/>'
            f'<circle cx="{x}" cy="{y}" r="{r * .45:.1f}" fill="#8edb36"/>')


def draw(calendar):
    water, pads, stops = [], [], []
    for w, week in enumerate(calendar["weeks"]):
        for day in week["contributionDays"]:
            x, y, n = LEFT + w * CELL, TOP + day["weekday"] * CELL, day["contributionCount"]
            if n:
                r = round(min(17, 9 + 2.2 * math.log2(n)), 1)
                pads.append(pad(x, y, r, (w * 47 + day["weekday"] * 31) % 360))
                stops.append((x, y))
            else:
                water.append(f'<circle cx="{x}" cy="{y}" r="2"/>')
    if len(stops) > MAX_HOPS:
        stops = [stops[round(i * (len(stops) - 1) / (MAX_HOPS - 1))] for i in range(MAX_HOPS)]

    total = calendar["totalContributions"]
    label = f"{total} contribution{'' if total == 1 else 's'} in the last year"
    frog = ""
    if stops:
        # One hop per second: sit for 55% of it, then jump along an arc.
        route = stops + stops[-2:0:-1] if len(stops) > 1 else stops
        path, times, points, lengths = f"M{route[0][0]} {route[0][1]}", [0], [0], [0]
        hops = len(route)
        for i in range(hops if hops > 1 else 0):
            (x0, y0), (x1, y1) = route[i], route[(i + 1) % hops]
            cx, cy = (x0 + x1) / 2, max(8, min(y0, y1) - 26 - abs(x1 - x0) * .12)
            path += f"Q{cx:.1f} {cy:.1f} {x1} {y1}"
            length, last = 0, (x0, y0)
            for s in range(1, 41):
                t = s / 40
                here = tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for a, c, b in ((x0, cx, x1), (y0, cy, y1)))
                length, last = length + math.dist(last, here), here
            lengths.append(lengths[-1] + length)
            times += [(i + .55) / hops, (i + 1) / hops]
        for total_length in lengths[1:]:
            points += [points[-1], total_length / lengths[-1]]
        motion = "" if hops < 2 else (
            f'<animateMotion dur="{hops}s" repeatCount="indefinite" calcMode="linear" path="{path}" '
            f'keyTimes="{";".join(f"{t:.4f}" for t in times)}" keyPoints="{";".join(f"{p:.4f}" for p in points)}"/>')
        at = "" if motion else f' transform="translate({route[0][0]} {route[0][1]})"'
        frog = f'''<g{at}>{motion}<g transform="translate(0 -5)">
<path d="M-15 9L-20 13M-15 9L-12 15M15 9L20 13M15 9L12 15" stroke="#ff7a1a" stroke-width="4" stroke-linecap="round"/>
<ellipse cy="3" rx="17" ry="12" fill="#3f9e2c"/><ellipse cy="0" rx="17" ry="11" fill="#b4ec3c"/>
<circle cx="-10" cy="-10" r="8" fill="#b4ec3c"/><circle cx="10" cy="-10" r="8" fill="#b4ec3c"/>
<circle cx="-10" cy="-10" r="5.5" fill="#d81e33"/><circle cx="10" cy="-10" r="5.5" fill="#d81e33"/>
<path d="M-10 -14Q-7 -10-10 -6Q-13 -10-10 -14ZM10 -14Q13 -10 10 -6Q7 -10 10 -14Z" fill="#1a0610"/>
<path d="M-11 2Q0 9 11 2" stroke="#1d5a24" stroke-width="2" fill="none" stroke-linecap="round"/></g></g>'''
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-label="{label}, drawn as lily pads with a frog hopping between them">
<rect width="{WIDTH}" height="{HEIGHT}" rx="22" fill="#1631a0"/>
<g fill="#4460d6">{"".join(water)}</g>{"".join(pads)}
<text x="{LEFT}" y="38" fill="#fff" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="20" font-weight="700">{label}</text>
{frog}</svg>'''


if __name__ == "__main__":
    login, target = sys.argv[1:]
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(draw(fetch(login)))
