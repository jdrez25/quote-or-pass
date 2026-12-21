"""Bundle the exact solver's decision table into one offline HTML file."""
import json
from pathlib import Path

from solver import LIMIT, policy


def decision_table():
    rows = {}
    for t in range(1, 13):
        for q in range(-LIMIT, LIMIT + 1):
            rows[f"{t},{q}"] = [
                (float(start), plan.low / 6**t, plan.high / 6**t, plan.action)
                for start, plan in policy(t, q)
            ]
    return json.dumps(rows, separators=(",", ":"))


def main():
    root = Path(__file__).resolve().parent
    template = (root / "explorer.html").read_text(encoding="utf-8")
    model = (root / "model.mjs").read_text(encoding="utf-8")
    if template.count("__MODEL__") != 1 or "</script" in model.lower():
        raise ValueError("cannot inline the model module")
    template = template.replace("__MODEL__", model)
    if template.count("__POLICY__") != 1:
        raise ValueError("expected one policy slot in explorer.html")
    output = root / "dist" / "play.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(template.replace("__POLICY__", decision_table()), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
