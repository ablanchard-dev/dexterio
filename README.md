<picture>
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/ablanchard-dev/ablanchard-dev/853e09f7b20396080fbace644822a79ba9302100/assets/motion-hd/dexterio-mobile.gif">
  <img src="https://raw.githubusercontent.com/ablanchard-dev/ablanchard-dev/853e09f7b20396080fbace644822a79ba9302100/assets/motion-hd/dexterio.gif" alt="DexterioBOT · A set of simulated strategy curves moving through time" width="100%">
</picture>

<sub>[DXT Research](https://github.com/ablanchard-dev) &nbsp; / &nbsp; Backtesting · US markets &nbsp; · &nbsp; [3D animation](https://raw.githubusercontent.com/ablanchard-dev/ablanchard-dev/853e09f7b20396080fbace644822a79ba9302100/assets/motion-hd/dexterio.gif) &nbsp; · &nbsp; [Still image](https://raw.githubusercontent.com/ablanchard-dev/ablanchard-dev/cd426122b922af6f1e0abc06374e0a621677ce43/assets/titanium/dexterio.jpg)</sub>

[Known limitations](#known-limitations) &nbsp; · &nbsp; [Stack](#stack) &nbsp; · &nbsp; [Tests](#tests)

DexterioBOT tests strategies on US index futures and ETFs such as SPY and QQQ. It keeps a record of rejected ideas so you can inspect what broke and why.

> ⚠️ **Status: research.** This is not a live or profitable trading system. Its value
> is the engineering and the methodology: a disciplined pipeline that tested ~20
> families of strategies and **falsified all of them** with proper statistical tests.
> That negative result is documented on purpose — avoiding self-deception *is* the point.

<details>
<summary><strong>Reading a rejected strategy</strong> · Diagram and example</summary>

```mermaid
flowchart TD
A[YAML playbook] --> B[Bar simulation]
B --> C[Out-of-sample results]
B --> D[Permutation tests]
C --> E[Strategy verdict]
D --> E
classDef core fill:#191920,stroke:#FF509E,color:#FFF7FB
class E core
```

Take one playbook and compare the ideal and conservative fill models over the same dates. Look at expectancy per trade. Entries at the signal bar’s close can still make the result optimistic.

**Suggested next check**  
Repeat with a later entry assumption and compare the change in expectancy with the original [limitations](#known-limitations).

</details>

## What it does

- **Backtest engine** — bar-by-bar simulation with realistic execution: intrabar
  stop/take-profit priority, trailing stops, break-even logic, time stops, and a
  pluggable **fill model** (ideal vs conservative with slippage + spread) so paper
  results can be reconciled against a realistic baseline.
- **Strategy definitions as data** — strategies ("playbooks") are described in YAML and
  loaded by the engine, so new ideas can be added without touching the core.
- **Statistical validation** — every strategy is judged on **expectancy per trade**, with
  walk-forward / out-of-sample windows, and **permutation tests** to check that results
  aren't just luck. Strategies that look good in-sample but fail a permutation test are
  archived, not shipped.
- **Full-stack** — Python/FastAPI backend with a React frontend for running and
  inspecting backtest campaigns.

![DexterioBOT dashboard: paper account, daily P&L, SPY/QQQ bias and structure, all-time stats](docs/dashboard.png)

## Known limitations

- **Entries fill at the close of the signal bar**, with slippage and commission from the
  cost model, while exits under the conservative model fill at the next bar's open. Real
  execution could only act after that close, so entries are slightly optimistic. Since no
  strategy survived, a stricter entry would only reinforce the negative result.
- Max drawdown is computed on realized equity (trade closes), not marked to market.

## What I learned building it

Across ~20 strategy families (pattern-based, momentum, mean-reversion, stat-arb,
event-driven, cross-asset), **none produced a robust edge** on free retail data for
liquid US/crypto markets. Each was killed by a pre-written rule, not by wishful
re-interpretation. The real deliverable is the **research discipline**: pre-registered
hypotheses, pre-written kill rules, honest statistics, and reusable infrastructure.

## Stack

`Python` · `FastAPI` · `React` · `numpy` / `pandas` · `pytest` · `yfinance` ·
YAML-driven strategy config

## Run (dev)

```bash
# Backend (run from backend/: server.py imports its routes relative to it)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --reload --port 8001   # the frontend expects 8001 ; API docs at http://127.0.0.1:8001/docs

# Frontend (from the repository root, in another terminal)
cd frontend && npm install && npm start
```

## Tests

CI (GitHub Actions) runs the full `pytest` suite on every push to `main`
(620 tests, no network or API keys required — the suite blocks outbound sockets on itself,
so a test that phoned home would fail instead of passing quietly on a connected machine),
plus a
separate smoke check on the backtest-campaign tooling
(`backend/scripts/backtest_campaign_smoke.py`).

```bash
# from the repository root (pytest.ini lives there), backend venv active
pip install pytest
pytest
```

Run from `backend/`, pytest ignores `pytest.ini` and also collects the integration
scripts, which need market data and a running server.

## Repository layout

```
backend/
├── engines/         # backtest engine, execution, fill models, pattern detectors
├── backtest/        # campaign runner
├── knowledge/       # YAML strategy definitions & campaigns
└── scripts/         # research / audit scripts (one-off analyses)
frontend/            # React UI
docs/                # methodology, roadmaps, verdicts, spec
```

---

*Solo project — autodidact. The interesting part is the methodology, not a P&L curve.*

---

<a href="https://github.com/ablanchard-dev"><img width="100%" src="https://raw.githubusercontent.com/ablanchard-dev/ablanchard-dev/edb1c33353f4785d3991c06272c768fb8bdbb7b2/assets/motion-hd/signature.gif" alt="DXT Research · Alexandre Blanchard"></a>

[Profile](https://github.com/ablanchard-dev) &nbsp; / &nbsp; [Edge Factory](https://github.com/ablanchard-dev/edge-factory#readme) &nbsp; · &nbsp; [Polyoracle](https://github.com/ablanchard-dev/polyoracle#readme) &nbsp; / &nbsp; [All repositories](https://github.com/ablanchard-dev?tab=repositories)
