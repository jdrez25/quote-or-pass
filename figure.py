"""Plot the exact first-action intervals for an initially flat dealer."""
from itertools import groupby, pairwise
from pathlib import Path

from solver import policy

COLORS = {"ask": "#b34d30", "pass": "#cdd4d5", "both": "#53549e", "bid": "#13786e"}


def intervals(t):
    starts = [(next(group)[0], action)
              for action, group in groupby(policy(t, 0), key=lambda pair: pair[1].action)]
    return [(left, end, action) for (left, action), (end, _) in pairwise(starts + [(1, None)])]


def figure():
    rows = [(t, intervals(t)) for t in range(1, 13)]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 295" role="img">',
        '<title>Opening quote by prior probability and number of rounds, zero inventory</title>',
        '<rect width="900" height="295" rx="8" fill="#f5f6f5"/>',
        '<g font-family="Arial, sans-serif" font-size="17" fill="#182b32">',
        '<text x="26" y="35" font-weight="bold">Optimal opening quote</text>',
        '<text x="26" y="77" font-size="15">Rounds</text>',
    ]
    for i, (label, color) in enumerate(COLORS.items()):
        x = 488 + 98 * i
        parts.append(f'<rect x="{x}" y="21" width="15" height="15" rx="2" fill="{color}"/>'
                     f'<text x="{x+22}" y="35">{label.capitalize()}</text>')
    for i in range(5):
        x = 114 + 185 * i
        parts.append(f'<text x="{x}" y="77" text-anchor="middle">{25*i}%</text>')

    y = 89
    for bands, group in groupby(rows, key=lambda row: row[1]):
        times = [t for t, _ in group]
        label = str(times[0]) if len(times) == 1 else f"{times[0]}–{times[-1]}"
        parts.append(f'<text x="80" y="{y+18}" text-anchor="end">{label}</text>')
        for a, b, action in bands:
            x = 114 + float(a) * 740
            width = float(b - a) * 740
            parts.append(f'<rect x="{x:.3f}" y="{y}" width="{width:.3f}" height="25" '
                         f'fill="{COLORS[action]}"><title>{action} from {float(a):.2%} '
                         f'to {float(b):.2%}</title></rect>')
        y += 33
    parts.append('<text x="484" y="278" text-anchor="middle">Prior probability of high settlement</text>')
    parts.append('</g></svg>')
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("opening.svg").write_text(figure(), encoding="utf-8")
