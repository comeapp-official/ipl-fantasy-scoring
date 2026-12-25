import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "python"))

from fantasy_scoring import load_rules, overs_to_decimal, score_player, score_squad, validate_squad  # noqa: E402


class ScoringEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.rules = load_rules()
        cls.sample = json.loads((ROOT / "examples" / "sample-t20-match.json").read_text(encoding="utf-8"))

    def test_overs_to_decimal(self) -> None:
        self.assertAlmostEqual(overs_to_decimal(4), 4.0)
        self.assertAlmostEqual(overs_to_decimal(3.3), 3.5)
        with self.assertRaises(ValueError):
            overs_to_decimal(2.6)

    def test_batting_fifty_and_strike_rate_bonus(self) -> None:
        res = score_player(
            {
                "name": "Opener",
                "team": "CSK",
                "role": "BAT",
                "runs": 54,
                "balls_faced": 30,
                "fours": 5,
                "sixes": 3,
                "catches": 1,
            },
            self.rules,
        )
        # 4 (XI) + 54 + 5 + 6 + 8 (50 bonus) + 6 (SR 180 > 170) + 8 (catch) = 91
        self.assertEqual(res["base_points"], 91.0)
        self.assertEqual(res["metrics"]["strike_rate"], 180.0)

    def test_bowling_three_wickets_economy_and_lbw(self) -> None:
        res = score_player(
            {
                "name": "Pacer",
                "team": "MI",
                "role": "BOWL",
                "wickets": 3,
                "lbw_or_bowled": 1,
                "maidens": 1,
                "overs": 4.0,
                "runs_conceded": 22,
            },
            self.rules,
        )
        # 4 (XI) + 75 (3W) + 8 (LBW) + 12 (maiden) + 4 (3W haul) + 4 (econ 5.50) = 107
        self.assertEqual(res["base_points"], 107.0)
        self.assertEqual(res["metrics"]["economy"], 5.5)

    def test_bowler_exempt_from_duck_and_sr_penalty(self) -> None:
        res = score_player(
            {
                "name": "Tailender",
                "team": "RCB",
                "role": "BOWL",
                "runs": 0,
                "balls_faced": 10,
                "dismissed": True,
            },
            self.rules,
        )
        self.assertEqual(res["base_points"], 4.0)

    def test_sample_match_valid_and_scored(self) -> None:
        result = score_squad(self.sample["players"], self.rules)
        self.assertTrue(result["validation"]["valid"], result["validation"]["errors"])
        self.assertEqual(result["validation"]["player_count"], 11)
        self.assertLessEqual(result["validation"]["total_credits"], 100.0)
        self.assertGreater(result["total_points"], 500.0)

    def test_credit_cap_violation_detected(self) -> None:
        over_budget = [dict(p, credits=10.0) for p in self.sample["players"]]
        res = validate_squad(over_budget, self.rules)
        self.assertFalse(res["valid"])
        self.assertTrue(any("exceeds cap" in e for e in res["errors"]))

    def test_python_and_node_parity_if_node_available(self) -> None:
        py_result = score_squad(self.sample["players"], self.rules)
        try:
            proc = subprocess.run(
                ["node", str(ROOT / "js" / "test.mjs")],
                capture_output=True,
                text=True,
                check=False,
            )
        except FileNotFoundError:
            self.skipTest("node not installed")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        # Also verify direct CLI exit 0
        cli_proc = subprocess.run(
            [sys.executable, "-m", "fantasy_scoring.cli", str(ROOT / "examples" / "sample-t20-match.json"), "--json"],
            cwd=str(ROOT / "python"),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(cli_proc.returncode, 0, cli_proc.stderr)
        cli_data = json.loads(cli_proc.stdout)
        self.assertEqual(cli_data["total_points"], py_result["total_points"])


if __name__ == "__main__":
    unittest.main()
