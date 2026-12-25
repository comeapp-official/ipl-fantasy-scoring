import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const DEFAULT_RULES_PATH = path.resolve(__dirname, "..", "rules", "t20-standard.json");

export function loadRules(rulesPath = DEFAULT_RULES_PATH) {
  return JSON.parse(fs.readFileSync(rulesPath, "utf8"));
}

export function oversToDecimal(overs) {
  const whole = Math.trunc(overs);
  const balls = Math.round((Number(overs) - whole) * 10);
  if (balls < 0 || balls >= 6) {
    throw new Error(`Invalid cricket overs notation: ${overs}`);
  }
  return whole + balls / 6;
}

function matchBand(value, bands) {
  for (const band of bands) {
    if (band.min !== null && band.min !== undefined && value < band.min) continue;
    if (band.max !== null && band.max !== undefined && value > band.max) continue;
    return Number(band.points);
  }
  return 0;
}

function round2(n) {
  return Math.round(n * 100) / 100;
}

export function scorePlayer(player, rules = loadRules()) {
  const role = String(player.role ?? "").toUpperCase();
  const playingPts = player.in_playing_xi !== false ? Number(rules.playing_xi.in_announced_lineup) : 0;

  const batCfg = rules.batting;
  const runs = Number(player.runs ?? 0);
  const ballsFaced = Number(player.balls_faced ?? 0);
  const fours = Number(player.fours ?? 0);
  const sixes = Number(player.sixes ?? 0);
  const dismissed = Boolean(player.dismissed ?? false);

  let battingPts =
    runs * Number(batCfg.run) +
    fours * Number(batCfg.boundary_four_bonus) +
    sixes * Number(batCfg.six_bonus);

  for (const m of batCfg.milestones) {
    if (runs >= Number(m.min_runs)) {
      battingPts += Number(m.bonus);
      break;
    }
  }
  if (runs === 0 && dismissed && !batCfg.duck_exempt_roles.includes(role)) {
    battingPts += Number(batCfg.duck_penalty);
  }

  let strikeRate = null;
  if (ballsFaced >= Number(batCfg.strike_rate_min_balls) && !batCfg.strike_rate_exempt_roles.includes(role)) {
    strikeRate = round2((runs / ballsFaced) * 100);
    battingPts += matchBand(strikeRate, batCfg.strike_rate_bands);
  }

  const bowlCfg = rules.bowling;
  const wickets = Number(player.wickets ?? 0);
  const lbwBowled = Number(player.lbw_or_bowled ?? 0);
  const maidens = Number(player.maidens ?? 0);
  const overs = Number(player.overs ?? 0);
  const runsConceded = Number(player.runs_conceded ?? 0);

  let bowlingPts =
    wickets * Number(bowlCfg.wicket) +
    lbwBowled * Number(bowlCfg.lbw_or_bowled_bonus) +
    maidens * Number(bowlCfg.maiden_over);

  for (const haul of bowlCfg.wicket_hauls) {
    if (wickets >= Number(haul.min_wickets)) {
      bowlingPts += Number(haul.bonus);
      break;
    }
  }

  let economy = null;
  const decimalOvers = overs > 0 ? oversToDecimal(overs) : 0;
  if (decimalOvers >= Number(bowlCfg.economy_min_overs)) {
    economy = round2(runsConceded / decimalOvers);
    bowlingPts += matchBand(economy, bowlCfg.economy_bands);
  }

  const fieldCfg = rules.fielding;
  const catches = Number(player.catches ?? 0);
  const stumpings = Number(player.stumpings ?? 0);
  const runOutDirect = Number(player.run_out_direct ?? 0);
  const runOutIndirect = Number(player.run_out_indirect ?? 0);

  const fieldingPts =
    catches * Number(fieldCfg.catch) +
    (catches >= 3 ? Number(fieldCfg.three_catch_bonus) : 0) +
    stumpings * Number(fieldCfg.stumping) +
    runOutDirect * Number(fieldCfg.run_out_direct) +
    runOutIndirect * Number(fieldCfg.run_out_indirect);

  const basePoints = round2(playingPts + battingPts + bowlingPts + fieldingPts);
  return {
    name: player.name ?? "Unknown",
    team: player.team ?? "",
    role,
    breakdown: {
      playing_xi: playingPts,
      batting: battingPts,
      bowling: bowlingPts,
      fielding: fieldingPts,
    },
    metrics: {
      strike_rate: strikeRate,
      economy,
    },
    base_points: basePoints,
  };
}

export function validateSquad(squad, rules = loadRules()) {
  const cfg = rules.squad_rules;
  const errors = [];

  if (squad.length !== Number(cfg.size)) {
    errors.push(`Squad must contain exactly ${cfg.size} players (got ${squad.length})`);
  }

  const names = squad.map((p) => p.name);
  if (new Set(names).size !== names.length) {
    errors.push("Duplicate players found in squad");
  }

  const totalCredits = round2(squad.reduce((sum, p) => sum + Number(p.credits ?? 0), 0));
  if (totalCredits > Number(cfg.credit_cap)) {
    errors.push(`Total credits ${totalCredits} exceeds cap ${cfg.credit_cap}`);
  }

  const roleCounts = {};
  const teamCounts = {};
  for (const p of squad) {
    const role = String(p.role ?? "").toUpperCase();
    roleCounts[role] = (roleCounts[role] ?? 0) + 1;
    if (p.team) {
      const team = String(p.team).toUpperCase();
      teamCounts[team] = (teamCounts[team] ?? 0) + 1;
    }
  }

  for (const role of Object.keys(roleCounts)) {
    if (!(role in cfg.roles)) {
      errors.push(`Unknown player role: ${role}`);
    }
  }
  for (const [role, limits] of Object.entries(cfg.roles)) {
    const count = roleCounts[role] ?? 0;
    if (count < limits.min || count > limits.max) {
      errors.push(`Role ${role} count ${count} outside allowed range ${limits.min}..${limits.max}`);
    }
  }
  for (const [team, count] of Object.entries(teamCounts)) {
    if (count > cfg.max_per_team) {
      errors.push(`Team ${team} has ${count} players (max ${cfg.max_per_team})`);
    }
  }

  const captains = squad.filter((p) => p.is_captain);
  const vcs = squad.filter((p) => p.is_vice_captain);
  if (captains.length !== 1) errors.push(`Squad must designate exactly 1 captain (got ${captains.length})`);
  if (vcs.length !== 1) errors.push(`Squad must designate exactly 1 vice-captain (got ${vcs.length})`);
  if (captains.length === 1 && vcs.length === 1 && captains[0].name === vcs[0].name) {
    errors.push("Captain and vice-captain must be different players");
  }

  return {
    valid: errors.length === 0,
    player_count: squad.length,
    total_credits: totalCredits,
    credits_remaining: round2(Number(cfg.credit_cap) - totalCredits),
    role_counts: roleCounts,
    team_counts: teamCounts,
    errors,
  };
}

export function scoreSquad(squad, rules = loadRules()) {
  const cfg = rules.squad_rules;
  const validation = validateSquad(squad, rules);
  let totalPoints = 0;

  const players = squad.map((player) => {
    const item = scorePlayer(player, rules);
    let multiplier = 1;
    let designation = null;
    if (player.is_captain) {
      multiplier = Number(cfg.captain_multiplier);
      designation = "C";
    } else if (player.is_vice_captain) {
      multiplier = Number(cfg.vice_captain_multiplier);
      designation = "VC";
    }
    const finalPoints = round2(item.base_points * multiplier);
    totalPoints += finalPoints;
    return {
      ...item,
      multiplier,
      designation,
      final_points: finalPoints,
    };
  });

  return {
    validation,
    total_points: round2(totalPoints),
    players,
  };
}
