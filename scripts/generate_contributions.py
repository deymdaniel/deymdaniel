#!/usr/bin/env python3
"""Generate assets/contributions.svg from GitHub's GraphQL contribution calendar."""

from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from datetime import datetime
from pathlib import Path

USERNAME = "deymdaniel"
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

LEVEL_COLORS = (
    (0, "#1d2126"),
    (2, "#133a24"),
    (5, "#1c5f36"),
    (9, "#2ea043"),
)
MAX_COLOR = "#3fb950"


def fetch_calendar() -> dict:
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "deymdaniel-profile-updater",
            },
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    else:
        res = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={QUERY}", "-F", f"login={USERNAME}"],
            check=True,
            capture_output=True,
            text=True,
        )
        data = json.loads(res.stdout)

    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def color_for_count(count: int) -> str:
    for threshold, color in LEVEL_COLORS:
        if count <= threshold:
            return color
    return MAX_COLOR


def render_svg(calendar: dict) -> str:
    weeks = calendar["weeks"][-53:]
    total = calendar["totalContributions"]

    width = 880
    height = 176
    start_x = 44
    start_y = 60
    cell = 11
    gap = 4
    step = cell + gap

    month_labels: list[tuple[int, str]] = []
    last_month = None
    for w_idx, week in enumerate(weeks):
        days = week["contributionDays"]
        if not days:
            continue
        dt = datetime.strptime(days[0]["date"], "%Y-%m-%d")
        month = dt.strftime("%b")
        if month != last_month:
            # Skip first label if it sits right next to the second month label
            if not (w_idx == 0 and len(weeks) > 1 and datetime.strptime(weeks[1]["contributionDays"][0]["date"], "%Y-%m-%d").strftime("%b") != month):
                month_labels.append((w_idx, month))
            last_month = month

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" fill="none">',
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="11.5" fill="#141619" stroke="#272b31"/>',
        '  <text x="24" y="34" fill="#f0f0ec" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="14" font-weight="500">Commit activity</text>',
        f'  <text x="{width - 24}" y="34" text-anchor="end" fill="#686e76" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="12" font-weight="400">{total} contributions in the last year</text>',
    ]

    for w_idx, month in month_labels:
        mx = start_x + w_idx * step
        lines.append(
            f'  <text x="{mx}" y="52" fill="#686e76" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="400">{month}</text>'
        )

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = start_x + w_idx * step
            y = start_y + d_idx * step
            fill = color_for_count(day["contributionCount"])
            lines.append(
                f'  <rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{fill}"/>'
            )

    # Bottom-right quiet legend
    legend_y = 158
    legend_colors = ["#1d2126", "#133a24", "#1c5f36", "#2ea043", "#3fb950"]
    lines.append(
        f'  <text x="736" y="{legend_y + 8}" text-anchor="end" fill="#686e76" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="400">Less</text>'
    )
    for idx, color in enumerate(legend_colors):
        lx = 744 + idx * 14
        lines.append(
            f'  <rect x="{lx}" y="{legend_y}" width="10" height="10" rx="2" fill="{color}"/>'
        )
    lines.append(
        f'  <text x="820" y="{legend_y + 8}" fill="#686e76" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="11" font-weight="400">More</text>'
    )

    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def main() -> None:
    calendar = fetch_calendar()
    svg = render_svg(calendar)
    out = Path(__file__).resolve().parent.parent / "assets" / "contributions.svg"
    out.write_text(svg, encoding="utf-8")
    print(f"Wrote {out} ({calendar['totalContributions']} contributions)")


if __name__ == "__main__":
    main()
