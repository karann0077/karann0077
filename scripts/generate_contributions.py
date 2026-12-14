#!/usr/bin/env python3
"""Build a self-hosted 3D contribution calendar for the profile README."""

from __future__ import annotations

import argparse
import html
import json
import math
import os
from pathlib import Path
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch_calendar(username: str, token: str) -> dict:
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode()
    request = Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "karann0077-profile-readme",
        },
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def palette(count: int) -> tuple[str, str, str]:
    if count == 0:
        return "#155356", "#0e3d42", "#104a4d"
    level = min(1.0, math.log1p(count) / math.log(50))
    low = (38, 132, 133)
    high = (126, 244, 212)
    top = tuple(round(a + (b - a) * level) for a, b in zip(low, high))
    front = tuple(round(v * 0.65) for v in top)
    side = tuple(round(v * 0.82) for v in top)
    as_hex = lambda c: "#" + "".join(f"{v:02x}" for v in c)
    return as_hex(top), as_hex(front), as_hex(side)


def polygon(points: list[tuple[float, float]], fill: str, **attrs: str) -> str:
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    extra = " ".join(f'{key.replace("_", "-")}="{value}"' for key, value in attrs.items())
    return f'<polygon points="{coords}" fill="{fill}" {extra}/>'


def render(calendar: dict, username: str) -> str:
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    total = calendar["totalContributions"]
    active = sum(day["contributionCount"] > 0 for day in days)
    peak = max(day["contributionCount"] for day in days)
    first_date, last_date = days[0]["date"], days[-1]["date"]
    pieces = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="380" viewBox="0 0 1100 380" role="img" aria-labelledby="title desc">',
        f'<title id="title">3D GitHub contribution calendar for {html.escape(username)}</title>',
        f'<desc id="desc">{total} contributions across {active} active days from {first_date} to {last_date}. Each 3D bar represents one day.</desc>',
        '<defs><linearGradient id="bg" x2="1" y2="1"><stop offset="0" stop-color="#082d33"/><stop offset="1" stop-color="#0a4548"/></linearGradient>',
        '<linearGradient id="sheen" x2="1" y2="0"><stop offset="0" stop-color="#87f5d6" stop-opacity=".08"/><stop offset="1" stop-color="#87f5d6" stop-opacity="0"/></linearGradient></defs>',
        '<rect x="1" y="1" width="1098" height="378" rx="22" fill="url(#bg)" stroke="#24787c" stroke-width="2"/>',
        '<rect x="1" y="1" width="1098" height="378" rx="22" fill="url(#sheen)"/>',
        '<path d="M285 40 V336" stroke="#398184" stroke-width="1" opacity=".5"/>',
        '<text x="44" y="63" fill="#75dcca" font-size="17" font-weight="700" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" letter-spacing="2">CONTRIBUTIONS</text>',
        '<text x="44" y="91" fill="#a7dad4" font-size="15" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">LAST 12 MONTHS</text>',
        f'<text x="39" y="178" fill="#f4fffb" font-size="83" font-weight="750" font-family="Inter, ui-sans-serif, system-ui, sans-serif">{total:,}</text>',
        '<text x="45" y="214" fill="#b2d6d3" font-size="18" font-family="ui-sans-serif, system-ui, sans-serif">GitHub contributions</text>',
        f'<text x="45" y="260" fill="#ddf4ec" font-size="18" font-family="ui-sans-serif, system-ui, sans-serif">{active} active days</text>',
        f'<text x="45" y="288" fill="#ddf4ec" font-size="18" font-family="ui-sans-serif, system-ui, sans-serif">{peak} on the busiest day</text>',
        '<text x="45" y="345" fill="#7fb5b2" font-size="12" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">SOURCE: GITHUB CALENDAR</text>',
        '<text x="320" y="51" fill="#b7e6db" font-size="15" font-weight="700" font-family="ui-sans-serif, system-ui, sans-serif">Each bar is one day of work</text>',
    ]

    start_x, start_y = 322.0, 118.0
    w_step, w_drop = 12.3, 1.45
    d_step, d_drop = 5.1, 8.0
    last_week = len(weeks) - 1
    platform = [
        (start_x - 14, start_y + 8),
        (start_x + last_week * w_step + 20, start_y + last_week * w_drop + 9),
        (start_x + last_week * w_step + 6 * d_step + 25, start_y + last_week * w_drop + 6 * d_drop + 18),
        (start_x + 6 * d_step - 10, start_y + 6 * d_drop + 17),
    ]
    pieces.append(polygon(platform, "#0b3036", stroke="#286c70", stroke_width="2"))

    bars: list[tuple[float, str]] = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            count = day["contributionCount"]
            x = start_x + wi * w_step + di * d_step
            y = start_y + wi * w_drop + di * d_drop
            height = 4 if count == 0 else min(65, 9 + 12 * math.log1p(count))
            top, front, side = palette(count)
            top_face = [(x, y - height), (x + 8, y - height + 1), (x + 13, y - height + 6), (x + 5, y - height + 5)]
            front_face = [(x, y - height), (x + 8, y - height + 1), (x + 8, y + 1), (x, y)]
            side_face = [(x + 8, y - height + 1), (x + 13, y - height + 6), (x + 13, y + 6), (x + 8, y + 1)]
            item = polygon(front_face, front) + polygon(side_face, side) + polygon(top_face, top)
            bars.append((y, item))
    pieces.extend(item for _, item in sorted(bars, key=lambda pair: pair[0]))

    pieces += [
        f'<text x="317" y="317" fill="#93c6c1" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{first_date[:7]}</text>',
        f'<text x="960" y="317" fill="#93c6c1" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{last_date[:7]}</text>',
        '<text x="733" y="352" fill="#9acbc4" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">LESS</text>',
    ]
    for i, count in enumerate((0, 1, 3, 8, 20)):
        top, _, _ = palette(count)
        pieces.append(f'<rect x="789" y="340" width="16" height="16" rx="3" fill="{top}" transform="translate({i * 25},0)"/>')
    pieces += [
        '<text x="937" y="352" fill="#9acbc4" font-size="13" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">MORE</text>',
        '</svg>',
    ]
    return "\n".join(pieces) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, help="Saved GraphQL response for local preview")
    parser.add_argument("--output", type=Path, default=ROOT / "assets" / "contributions-3d.svg")
    args = parser.parse_args()
    username = os.environ.get("PROFILE_USERNAME", "karann0077")
    if args.input:
        result = json.loads(args.input.read_text())
        calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is required unless --input is provided")
        calendar = fetch_calendar(username, token)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(calendar, username))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
