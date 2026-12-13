# TV Line

**Analyze five TV Line GT levels and plot options volume spikes in TradingView.**

[Version 2.2](#versions) · [Codex](SKILL.md) · Python 3.11+ · [Русский](README.md)

[Features](#features) · [Install](#install) · [Commands](#commands) · [FAQ](#faq)

<!-- TVL:04 full chart -->

<a name="features"></a>

## What TV Line does

Give Codex a stock or watchlist. The skill compares the price with forecasts and reports in chat. The TV Line GT indicator displays the chart levels.

```text
$tv-line Analyze the five TV Line GT levels on ACN.
```

The result shows the distance to four targets and the price change since the forecast date. No duplicate drawings.

## Why use TV Line?

When reviewing a watchlist, distinguish a revised target from a color change caused by price movement.

- **Compare price with analyst expectations.** See how far the stock is from the median target and how widely the estimates vary.
- **Check your own levels.** If you marked $16 on PCG, you can see right on the chart that 22,700 call contracts traded at that strike for the January 15 expiry.
- **Review what changed.** Ask TV Line to compare the last two saved observations or show the distance between nearby levels without adding any lines.

<!-- TVL:01 clean chart + TVL:04 full chart; same viewport; Before and after -->

## Analyst targets

Green targets are above the stock price, red ones below. Equal prices use the chart text color. The baseline is always dashed gray.

<!-- TVL:05 analyst forecast panel -->
<!-- TVL:02 forecast lines only -->

| Level | Meaning | Percentage |
| :--- | :--- | :--- |
| Мин, Мед, Ср, Макс | Low, median, mean and high one-year targets | From current price to target |
| База | Daily close on the forecast date | From baseline to current price |

Repeated targets, clusters, common revisions and a previous median remain in the analysis. Up to three additional observations, without drawings.

## CALL and PUT

TV Line reads the options volume heatmap with **1 year → Calls and puts → All strikes**. One year is the expiry horizon. The skill compares contract volumes at neighboring strikes within each expiry to find spikes.

<!-- TVL:06 option volume heatmap, 1y, both sides, all strikes -->
<!-- TVL:03 option lines only -->

**Reading the labels on PCG.** The strike is on the price scale. The label shows the expiry date and contract volume.

| Source data | On your chart |
| :--- | :--- |
| 22.7K calls traded at the 16 strike, January 15 expiry | At **16**: `15.01 - 22,7K` |
| 10.35K puts traded at the 14 strike, same expiry | At **14**: `15.01 - 10,35K` |

**Two expiries, one line.** On PCG, two put volumes stood out at the 10 strike:

```text
17.06 - 1,22K · 17.09 - 5,94K
```

That is 1,220 contracts expiring June 17 and 5,940 expiring September 17. If a call qualifies at the same strike, it gets a separate blue line with its label on the opposite side.

Standard lines are **2 px** wide and exceptional ones **3 px**. A single cell must meet the width criteria. Volumes across dates are not added together for this test.

## How it works

1. Specify a ticker or list. Only forecasts are analyzed by default.
2. Codex checks the symbol and exchange and reads the requested data.
3. The skill calculates distances and colors and checks for overlaps on request.
4. Only when plotting options does Codex check chart objects, update lines and save the layout.

## Managing chart objects

<!-- TVL:07 TradingView object tree -->

Hide **CALL** and **PUT** separately. Option lines are locked. Manual drawings, forecasts, indicators and orders stay untouched.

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
- For all five levels, provide access to TV Line GT via TradingView MCP or its Data Window. Missing baseline data is reported.
- To plot options, open the layout in a signed-in Codex browser.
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
| `Check forecasts on RTX and TTMI` | Read-only analysis |
| `Mark options on PCG` | Draws calls and puts only |
| `Mark everything on GE` | Analyze forecasts and add missing option lines |
| `Update options on the red watchlist` | Refreshes strikes, dates and archived levels |
| `Update everything on HUT` | Recalculate forecasts and update option lines |
| `Find overlaps on PCG` | Reports nearby prices, sources and distances in chat |
| `Show options changes on RTX` | Compares the two latest saved observations |
| `Resume` | Continues the interrupted list |
| `Clean up stale options on GE` | Deletes only TV Line options levels that no longer qualify |

<a name="faq"></a>
## FAQ

<details>
<summary><strong>Where do I paste the code in Pine Editor?</strong></summary>

Nowhere. The skill runs in Codex. TV Line GT is a separate indicator.

</details>

<details>
<summary><strong>How does “mark” differ from “update”?</strong></summary>

For options, Mark adds missing lines. Update refreshes existing lines and manages the archive. Both leave forecast drawings untouched.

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

### v2.2 · Five TV Line GT levels without duplicate drawings

- Added the baseline. Analysis covers colors, percentages and overlaps for all five levels.
- The skill no longer creates, edits or deletes forecast lines.
- Options selection, plotting and archiving are unchanged.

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
