import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { loadRules, oversToDecimal, scorePlayer, scoreSquad, validateSquad } from "./index.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rules = loadRules();
const sample = JSON.parse(
  fs.readFileSync(path.resolve(__dirname, "..", "examples", "sample-t20-match.json"), "utf8")
);

test("oversToDecimal converts cricket notation", () => {
  assert.equal(oversToDecimal(4), 4);
  assert.equal(oversToDecimal(3.3), 3.5);
  assert.throws(() => oversToDecimal(1.7));
});

test("scores a T20 fifty with strike-rate bonus", () => {
  const res = scorePlayer(
    {
      name: "Opener",
      team: "CSK",
      role: "BAT",
      runs: 54,
      balls_faced: 30,
      fours: 5,
      sixes: 3,
      catches: 1,
    },
    rules
  );
  assert.equal(res.base_points, 91);
  assert.equal(res.metrics.strike_rate, 180);
});

test("validates and scores sample 11-player XI", () => {
  const res = scoreSquad(sample.players, rules);
  assert.equal(res.validation.valid, true);
  assert.equal(res.validation.player_count, 11);
  assert.ok(res.total_points > 500);
});

test("rejects squad over 100-credit cap", () => {
  const overBudget = sample.players.map((p) => ({ ...p, credits: 10 }));
  const res = validateSquad(overBudget, rules);
  assert.equal(res.valid, false);
});
