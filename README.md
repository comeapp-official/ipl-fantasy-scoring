# ipl-fantasy-scoring

[![CI](https://github.com/comeapp-official/ipl-fantasy-scoring/actions/workflows/ci.yml/badge.svg)](https://github.com/comeapp-official/ipl-fantasy-scoring/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/comeapp-official/ipl-fantasy-scoring?display_name=tag)](https://github.com/comeapp-official/ipl-fantasy-scoring/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Open-source **T20 / IPL fantasy cricket scoring rules dataset** (`rules/t20-standard.json`) paired with zero-dependency **Python** and **Node.js** scoring engines and a **100-credit 11-player XI validator**.

Try the interactive browser version at **[comeapp-official.github.io/#points-calc](https://comeapp-official.github.io/#points-calc)**, or read the full scoring & IPL matchday guides at [come.app/fantasy-cricket/points/](https://come.app/fantasy-cricket/points/) and [come.app/ipl/](https://come.app/ipl/).

## What Is Included

- `rules/t20-standard.json` — Machine-readable T20 / IPL fantasy scoring rules:
  - Playing XI, batting runs, boundary & six bonuses, 30 / 50 / 100 milestones, duck penalties, and strike-rate bands (min 10 balls, bowlers exempt)
  - Bowling wickets, LBW/bowled bonus, maiden overs, 3W / 4W / 5W hauls, and economy-rate bands (min 2 overs)
  - Fielding catches, 3-catch bonus, stumpings, direct and indirect run-outs
  - 100-credit cap, 11-player XI role bounds (`WK`, `BAT`, `AR`, `BOWL`), `2x` Captain and `1.5x` Vice-Captain multipliers
- `python/fantasy_scoring/` — Zero-dependency Python 3.9+ library & CLI
- `js/index.mjs` — Zero-dependency ES module for Node.js 18+
- `examples/sample-t20-match.json` — Sample 11-player T20 match fixture

## Quick Start

### Python CLI

```bash
PYTHONPATH=python python3 -m fantasy_scoring.cli examples/sample-t20-match.json
```

### Python Library

```python
from fantasy_scoring import score_player, score_squad

player_result = score_player({
    "name": "Opener",
    "team": "CSK",
    "role": "BAT",
    "runs": 54,
    "balls_faced": 30,
    "fours": 5,
    "sixes": 3,
    "catches": 1,
})
print(player_result["base_points"])  # 91.0
```

### Node.js (ES Module)

```js
import { scorePlayer, validateSquad, scoreSquad } from "./js/index.mjs";

const res = scorePlayer({
  name: "Pacer",
  team: "MI",
  role: "BOWL",
  wickets: 3,
  lbw_or_bowled: 1,
  maidens: 1,
  overs: 4.0,
  runs_conceded: 22,
});
console.log(res.base_points); // 107
```

## Running Tests

```bash
# Python tests
python3 -m unittest discover -s python/tests -v

# Node.js tests
npm test
```

## References

- Online Interactive Calculator: [https://comeapp-official.github.io/#points-calc](https://comeapp-official.github.io/#points-calc)
- Fantasy Cricket Points Guide: [https://come.app/fantasy-cricket/points/](https://come.app/fantasy-cricket/points/)
- IPL Matchday Overview: [https://come.app/ipl/](https://come.app/ipl/)
- How to Play: [https://come.app/how-to-play/](https://come.app/how-to-play/)

## License

MIT — see [LICENSE](LICENSE).
