<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/tv-line-dark.svg">
    <img src="assets/tv-line.svg" width="270" alt="TV Line">
  </picture>
</p>

<p align="center">
  <strong>Analyst targets and options volume spikes, right on your TradingView chart.</strong>
</p>

<p align="center">
  <a href="#versions"><img alt="TV Line 2.1" src="https://img.shields.io/badge/TV%20Line-v2.1-098b76?style=flat-square"></a>
  <a href="SKILL.md"><img alt="Codex skill" src="https://img.shields.io/badge/Codex-skill-334155?style=flat-square"></a>
  <a href="#install"><img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-2867ce?style=flat-square"></a>
  <a href="https://github.com/NGerasimoB/tv-line/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/NGerasimoB/tv-line?style=flat-square&amp;color=475569&amp;label=Stars"></a>
</p>

<p align="center">
  <a href="README.md">RU</a> · <strong>EN</strong>
  &nbsp; / &nbsp;
  <a href="#features">Features</a> ·
  <a href="#install">Install</a> ·
  <a href="#commands">Commands</a> ·
  <a href="#faq">FAQ</a>
</p>

<p align="center"><img width="100%" src="assets/cover.png" alt="Illustration: from an options heatmap to levels on a candlestick chart"></p>

<!-- TVL:04 full chart -->

<p align="center">🟢 <strong>Analyst targets</strong> &nbsp;&nbsp; 🔵 <strong>CALL</strong> &nbsp;&nbsp; 🔴 <strong>PUT</strong></p>

<a name="features"></a>
## What TV Line does

Instead of opening each forecast, scanning the options heatmap and copying prices by hand, give Codex one instruction:

```text
$tv-line Mark analyst targets on RTX and TTMI.
```

You get native horizontal lines on each TradingView chart. Hide a group when you want a clean view, or update the levels without starting over. Run it on a single symbol or an entire watchlist.

## Before and after

<!-- TVL:01 clean chart + TVL:04 full chart; same viewport -->

| Source data | On your chart |
| :--- | :--- |
| Median analyst price target | 🟢 A line labeled `Мед` at the target price |
| 22.7K calls traded at the 16 strike, January 15 expiry | 🔵 At **16**: `15.01 - 22,7K` |
| 10.35K puts traded at the 14 strike, same expiry | 🔴 At **14**: `15.01 - 10,35K` |

Both options examples come from the same PCG heatmap. The number after the date is contract volume. Read the strike on the price scale.

## 🟢 Analyst targets

TV Line reads four one-year price targets from TradingView. It retrieves the median separately because the other three values cannot tell you what it is. The labels below match what the skill writes on the chart.

<!-- TVL:05 analyst forecast panel -->
<!-- TVL:02 forecast lines only -->

| Label | Target | Width |
| :--- | :--- | :--- |
| `Мин` | Lowest | 2 px |
| **`Мед`** | **Median** | **3 px** |
| `Ср` | Mean | 2 px |
| `Макс` | Highest | 2 px |

Thinner **1 px** lines highlight repeated targets, clusters of nearby estimates or several analysts revising toward the same price. A previous median can also appear after a substantial shift. There are at most three additional lines.

## 🔵 CALL and 🔴 PUT

TV Line reads the options volume heatmap with **1 year → Calls and puts → All strikes**. One year is the expiry horizon. The skill compares contract volumes at neighboring strikes within each expiry to find spikes.

<!-- TVL:06 option volume heatmap, 1y, both sides, all strikes -->
<!-- TVL:03 option lines only -->

**Two expiries, one line.** On PCG, two put volumes stood out at the 10 strike:

```text
17.06 - 1,22K · 17.09 - 5,94K
```

That is 1,220 contracts expiring June 17 and 5,940 expiring September 17. If a call qualifies at the same strike, it gets a separate blue line with its label on the opposite side.

Standard lines are **2 px** wide and exceptional ones **3 px**. A single cell must meet the width criteria. Volumes across dates are not added together for this test.

## How it works

![Request → Data → Filter → Lines](assets/flow.en.svg)

1. **Request.** Name a symbol or watchlist and the levels you want. Analyst targets are the default.
2. **Data.** Codex checks the exchange, reads the requested sources and inspects existing lines.
3. **Filter.** Local Python scripts select levels and match them to chart objects, including hidden ones.
4. **Lines.** Codex applies the changes and saves the layout after each modified symbol. If interrupted, say `Resume` to recover the queue and exclusions.

## Managing chart objects

<!-- TVL:07 TradingView object tree -->

In TradingView’s Object Tree, toggle **Прогнозы** (forecasts), **CALL** and **PUT** independently. TV Line locks its lines and leaves manual drawings, indicators and orders alone.

When you update options, levels that no longer qualify move to the hidden **Архив** (archive) group. If a strike qualifies again, the same object returns. If only one expiry drops out, just its label changes. Deletion requires a separate cleanup request.

<a name="install"></a>
## Installation

**Paste this into Codex:**

```text
Install TV Line from https://github.com/NGerasimoB/tv-line, branch main.
Copy SKILL.md, scripts/ and references/ from the repository root into
$CODEX_HOME/skills/tv-line/ (default: ~/.codex/skills/tv-line/).
Preserve local edits. Check Python 3.11+, required files and skill discovery.
Report anything missing. Do not open TradingView or modify charts during setup.
```

<details>
<summary><strong>Requirements and TradingView setup</strong></summary>

- Codex with its in-app browser. The skill files can be installed on Windows, macOS and Linux.
- Python 3.11 or newer, standard library only.
- For charting, sign in to TradingView in the Codex browser and open the intended layout.
- Connect TradingView MCP for watchlists. Options mode only covers requested stocks on your BingX watchlist with access to the volume heatmap.

</details>

<details>
<summary><strong>Manual installation</strong></summary>

Download the [main ZIP](https://github.com/NGerasimoB/tv-line/archive/refs/heads/main.zip) and extract it, or run:

```sh
git clone --depth 1 https://github.com/NGerasimoB/tv-line.git
```

Copy the three items below from the repository root into `tv-line`. On Windows the default folder is `%USERPROFILE%\.codex\skills\tv-line\`. If you set `CODEX_HOME`, use its `skills` subdirectory.

```text
~/.codex/skills/tv-line/
├── SKILL.md
├── references/
│   └── run.md
└── scripts/
    ├── levels.py
    ├── plan.py
    └── tv_line.py
```

</details>

<details>
<summary><strong>Verify, update or uninstall</strong></summary>

- Type `$tv-line` in a new chat. Select the skill and ask: “What inputs do you need for analyst targets? Do not open the chart.”
- To update, get the latest ZIP or run `git pull --ff-only` in a clean clone. Save local edits and replace all three items shown above.
- To uninstall, remove only the `tv-line` skill directory and start a new chat. TradingView drawings and local progress data are stored separately.

</details>

<a name="commands"></a>
## Commands

**Try a preview without chart changes:**

```text
$tv-line Preview the options filter on PCG without drawing anything.
```

Start each of these examples with `$tv-line` too.

| Command | Result |
| :--- | :--- |
| `Mark analyst targets on RTX and TTMI` | Adds missing forecast lines |
| `Mark options on PCG` | Draws calls and puts only |
| `Mark everything on GE` | Adds both sources on GE |
| `Update options on the red watchlist` | Refreshes strikes, dates and archived levels |
| `Update everything on HUT` | Refreshes both sources on HUT |
| `Find overlaps on PCG` | Reports nearby prices, sources and distances in chat |
| `Show options changes on RTX` | Compares the two latest saved observations |
| `Resume` | Continues the interrupted list |
| `Clean up stale options on GE` | Deletes only TV Line options levels that no longer qualify |

<a name="faq"></a>
## FAQ

<details>
<summary><strong>Where do I paste the code in Pine Editor?</strong></summary>

Nowhere. TV Line runs in Codex. Python calculates the levels and Codex draws them using TradingView’s native tools.

</details>

<details>
<summary><strong>How does “mark” differ from “update”?</strong></summary>

Mark adds missing lines. Update also refreshes existing levels and labels. For options it manages the archive too.

</details>

<details>
<summary><strong>Why are there fewer lines than volume spikes?</strong></summary>

Each stock has its own threshold. When distinct strikes are less than half a daily ATR apart, only the stronger one remains. Multiple expiries on the same side and strike share one label.

</details>

<details>
<summary><strong>Can I compare levels without drawing anything?</strong></summary>

Yes. Preview, overlap search and change comparison report in chat without modifying your layout, history or progress.

</details>

<a name="versions"></a>
<details>
<summary><strong>Version history</strong></summary>

### v2.1 · Adaptive selection and automatic archiving

- Each stock is evaluated separately. Four expiry windows help find spikes, while line width is determined across the entire one-year map.
- An adaptive floor of 100 to 200 contracts replaces fixed line quotas. Final thresholds account for the peak and total volume on each side.
- The strongest spike at a strike receives half the second spike’s weight from a different expiry. Distant strikes are discounted, while levels within 1.5 daily ATR get a 40% boost.
- Equal adjacent peaks favor confirmation on another date, then proximity to spot. Distinct strikes must be at least half a daily ATR apart. Calls and puts can coexist at the same strike.
- Exceptional lines are now **3 px instead of 4 px**. One cell must reach all four thresholds: 3,000 contracts, 60% of the largest cell across calls and puts, 25% of side volume for that expiry, and six times the local median.
- Updates archive expired and filtered-out lines. Returning strikes reuse their old objects. If one date expires, just the label changes. Cleanup is separate.

### v2.0 · Expanded forecasts, groups and watchlists

- Up to three extra forecast lines use the latest decision per firm to identify repeated targets, clusters, common revisions or a previous median after a significant shift.
- Expiry windows: 0–7, 8–30, 31–90 and 91–365 days. Added checks for completeness, actual strikes, nearby peaks, recurrence, volatility and open interest.
- At this version the cap was eight regular levels per side plus all exceptional levels at 4 px. Median targets became 3 px and extra targets 1 px.
- Added separate groups, label spacing, object identifiers, legacy recognition and batch paste checks.
- Added mark, update and cleanup modes, read-only comparisons against confirmed GT levels, local calculations, saved observations and resumable queues.

### [v1.1.0](https://github.com/NGerasimoB/tv-line/releases/tag/v1.1.0) · Options volume

Added a one-year heatmap, up to three peaks per side, colored calls and puts, combined date labels, compact forecasts and duplicate prevention. Removed the mandatory second chart pass.

### [v1.0.0](https://github.com/NGerasimoB/tv-line/releases/tag/v1.0.0) · First release

Four locked green analyst lines at 2 px with full labels, exchange and coordinate checks, updates and layout saving.

</details>

<details>
<summary><strong>Technical documentation</strong></summary>

- [Codex instructions](SKILL.md) and [execution protocol](references/run.md)
- [Level selection](scripts/levels.py) · [Object matching](scripts/plan.py) · [Execution and progress](scripts/tv_line.py)
- Progress database: `~/.codex/tv-line/progress.sqlite`

</details>

<details>
<summary><strong>License</strong></summary>

No repository-wide license is specified.

</details>

---

<p align="center">
  <strong>Nikita Gerasimov</strong> · <a href="https://github.com/NGerasimoB">NGerasimoB</a><br>
  <a href="https://github.com/NGerasimoB/adaptive-summary-ng">Summ 2</a> ·
  <a href="https://github.com/NGerasimoB/media-studio">Media Studio</a> ·
  <a href="https://github.com/NGerasimoB/github-manager">GitHub Manager</a>
</p>
