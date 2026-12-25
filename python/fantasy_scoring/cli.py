#!/usr/bin/env python3
"""Command-line runner for T20 / IPL fantasy cricket scoring and XI validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .engine import DEFAULT_RULES_PATH, load_rules, score_squad


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate and score a T20 / IPL fantasy cricket XI from a JSON fixture."
    )
    parser.add_argument("match_json", type=Path, help="Path to a JSON file containing a 'players' array")
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES_PATH, help="Optional custom rules JSON")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args(argv)

    with args.match_json.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)

    players = payload["players"] if isinstance(payload, dict) else payload
    rules = load_rules(args.rules)
    result = score_squad(players, rules)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        v = result["validation"]
        status = "VALID" if v["valid"] else "INVALID"
        print(f"Squad status: {status} ({v['player_count']} players, {v['total_credits']}/100.0 credits)")
        if v["errors"]:
            for err in v["errors"]:
                print(f"  - ERROR: {err}")
        print("")
        print(f"{'Player':<20} {'Team':<5} {'Role':<5} {'Tag':<4} {'Base':>7} {'Final':>8}")
        print("-" * 55)
        for p in result["players"]:
            tag = p["designation"] or "-"
            print(
                f"{p['name']:<20} {p['team']:<5} {p['role']:<5} {tag:<4} "
                f"{p['base_points']:>7.1f} {p['final_points']:>8.1f}"
            )
        print("-" * 55)
        print(f"Total Fantasy Points: {result['total_points']:.1f}")

    return 0 if result["validation"]["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
