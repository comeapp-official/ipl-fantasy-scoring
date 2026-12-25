"""Standard T20 / IPL fantasy cricket scoring and 100-credit squad validation."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

_PKG_RULES = Path(__file__).resolve().parent / "data" / "t20-standard.json"
_REPO_RULES = Path(__file__).resolve().parents[2] / "rules" / "t20-standard.json"
DEFAULT_RULES_PATH = _PKG_RULES if _PKG_RULES.is_file() else _REPO_RULES


def load_rules(path: Path = DEFAULT_RULES_PATH) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def overs_to_decimal(overs: float | int) -> float:
    """Convert cricket overs notation (e.g. 3.4 = 3 overs 4 balls) to decimal overs."""
    whole = int(overs)
    balls = round((float(overs) - whole) * 10)
    if balls < 0 or balls >= 6:
        raise ValueError(f"Invalid cricket overs notation: {overs} (balls part must be 0..5)")
    return whole + (balls / 6.0)


def _match_band(value: float, bands: list[dict[str, Any]]) -> float:
    for band in bands:
        lo = band.get("min")
        hi = band.get("max")
        if lo is not None and value < lo:
            continue
        if hi is not None and value > hi:
            continue
        return float(band["points"])
    return 0.0


def score_player(player: dict[str, Any], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    """Compute itemized and total T20 fantasy points for a single player statline."""
    r = rules or load_rules()
    role = str(player.get("role", "")).upper()

    playing_pts = float(r["playing_xi"]["in_announced_lineup"]) if player.get("in_playing_xi", True) else 0.0

    # Batting
    bat_cfg = r["batting"]
    runs = int(player.get("runs", 0))
    balls_faced = int(player.get("balls_faced", 0))
    fours = int(player.get("fours", 0))
    sixes = int(player.get("sixes", 0))
    dismissed = bool(player.get("dismissed", False))

    batting_pts = (
        runs * float(bat_cfg["run"])
        + fours * float(bat_cfg["boundary_four_bonus"])
        + sixes * float(bat_cfg["six_bonus"])
    )
    for milestone in bat_cfg["milestones"]:
        if runs >= int(milestone["min_runs"]):
            batting_pts += float(milestone["bonus"])
            break

    if runs == 0 and dismissed and role not in bat_cfg["duck_exempt_roles"]:
        batting_pts += float(bat_cfg["duck_penalty"])

    strike_rate = None
    if balls_faced >= int(bat_cfg["strike_rate_min_balls"]) and role not in bat_cfg["strike_rate_exempt_roles"]:
        strike_rate = round((runs / balls_faced) * 100.0, 2)
        batting_pts += _match_band(strike_rate, bat_cfg["strike_rate_bands"])

    # Bowling
    bowl_cfg = r["bowling"]
    wickets = int(player.get("wickets", 0))
    lbw_bowled = int(player.get("lbw_or_bowled", 0))
    maidens = int(player.get("maidens", 0))
    overs = float(player.get("overs", 0.0))
    runs_conceded = int(player.get("runs_conceded", 0))

    bowling_pts = (
        wickets * float(bowl_cfg["wicket"])
        + lbw_bowled * float(bowl_cfg["lbw_or_bowled_bonus"])
        + maidens * float(bowl_cfg["maiden_over"])
    )
    for haul in bowl_cfg["wicket_hauls"]:
        if wickets >= int(haul["min_wickets"]):
            bowling_pts += float(haul["bonus"])
            break

    economy = None
    decimal_overs = overs_to_decimal(overs) if overs > 0 else 0.0
    if decimal_overs >= float(bowl_cfg["economy_min_overs"]):
        economy = round(runs_conceded / decimal_overs, 2)
        bowling_pts += _match_band(economy, bowl_cfg["economy_bands"])

    # Fielding
    field_cfg = r["fielding"]
    catches = int(player.get("catches", 0))
    stumpings = int(player.get("stumpings", 0))
    run_out_direct = int(player.get("run_out_direct", 0))
    run_out_indirect = int(player.get("run_out_indirect", 0))

    fielding_pts = (
        catches * float(field_cfg["catch"])
        + (float(field_cfg["three_catch_bonus"]) if catches >= 3 else 0.0)
        + stumpings * float(field_cfg["stumping"])
        + run_out_direct * float(field_cfg["run_out_direct"])
        + run_out_indirect * float(field_cfg["run_out_indirect"])
    )

    base_total = round(playing_pts + batting_pts + bowling_pts + fielding_pts, 2)
    return {
        "name": player.get("name", "Unknown"),
        "team": player.get("team", ""),
        "role": role,
        "breakdown": {
            "playing_xi": playing_pts,
            "batting": batting_pts,
            "bowling": bowling_pts,
            "fielding": fielding_pts,
        },
        "metrics": {
            "strike_rate": strike_rate,
            "economy": economy,
        },
        "base_points": base_total,
    }


def validate_squad(squad: list[dict[str, Any]], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate an 11-player fantasy cricket XI against 100-credit and role constraints."""
    r = rules or load_rules()
    cfg = r["squad_rules"]
    errors: list[str] = []

    if len(squad) != int(cfg["size"]):
        errors.append(f"Squad must contain exactly {cfg['size']} players (got {len(squad)})")

    names = [p.get("name") for p in squad]
    if len(set(names)) != len(names):
        errors.append("Duplicate players found in squad")

    total_credits = round(sum(float(p.get("credits", 0.0)) for p in squad), 2)
    if total_credits > float(cfg["credit_cap"]):
        errors.append(f"Total credits {total_credits} exceeds cap {cfg['credit_cap']}")

    role_counts = Counter(str(p.get("role", "")).upper() for p in squad)
    allowed_roles = set(cfg["roles"].keys())
    unknown_roles = set(role_counts.keys()) - allowed_roles
    if unknown_roles:
        errors.append(f"Unknown player roles: {sorted(unknown_roles)}")
    for role, limits in cfg["roles"].items():
        count = role_counts.get(role, 0)
        if count < int(limits["min"]) or count > int(limits["max"]):
            errors.append(f"Role {role} count {count} outside allowed range {limits['min']}..{limits['max']}")

    team_counts = Counter(str(p.get("team", "")).upper() for p in squad if p.get("team"))
    for team, count in team_counts.items():
        if count > int(cfg["max_per_team"]):
            errors.append(f"Team {team} has {count} players (max {cfg['max_per_team']})")

    captains = [p for p in squad if p.get("is_captain")]
    vcs = [p for p in squad if p.get("is_vice_captain")]
    if len(captains) != 1:
        errors.append(f"Squad must designate exactly 1 captain (got {len(captains)})")
    if len(vcs) != 1:
        errors.append(f"Squad must designate exactly 1 vice-captain (got {len(vcs)})")
    if captains and vcs and captains[0].get("name") == vcs[0].get("name"):
        errors.append("Captain and vice-captain must be different players")

    return {
        "valid": len(errors) == 0,
        "player_count": len(squad),
        "total_credits": total_credits,
        "credits_remaining": round(float(cfg["credit_cap"]) - total_credits, 2),
        "role_counts": dict(role_counts),
        "team_counts": dict(team_counts),
        "errors": errors,
    }


def score_squad(squad: list[dict[str, Any]], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate and score a full 11-player fantasy cricket XI with C (2x) and VC (1.5x)."""
    r = rules or load_rules()
    cfg = r["squad_rules"]
    validation = validate_squad(squad, r)

    scored_players: list[dict[str, Any]] = []
    total_points = 0.0
    for player in squad:
        item = score_player(player, r)
        multiplier = 1.0
        tag = None
        if player.get("is_captain"):
            multiplier = float(cfg["captain_multiplier"])
            tag = "C"
        elif player.get("is_vice_captain"):
            multiplier = float(cfg["vice_captain_multiplier"])
            tag = "VC"
        final_pts = round(item["base_points"] * multiplier, 2)
        item["multiplier"] = multiplier
        item["designation"] = tag
        item["final_points"] = final_pts
        total_points += final_pts
        scored_players.append(item)

    return {
        "validation": validation,
        "total_points": round(total_points, 2),
        "players": scored_players,
    }
