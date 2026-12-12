# TV Line

[Русский](README.md) · Codex · 2026.12.13

Plot analyst targets and unusual options volume on TradingView charts.

![PCG](assets/pcg-options-chart.png)

## Example

> `$tv-line` Mark analyst targets only on NYSE:PCG. Skip options.

## Agent installation prompt

> Install only tv-line from https://github.com/NGerasimoB/tv-line into Codex using the default branch. Follow the README mapping and requirements, preserve local edits and exclude .git. Check SKILL.md names and dependencies. Report installed paths and missing tools without running a production task.

## Manual setup

Codex skill files: Windows, macOS and Linux. Runtime requirements depend on the task.

Python 3.11+ (standard library). Sign in to TradingView in the Codex in-app browser and open the target layout. Lists require TradingView MCP; options also require the BingX watchlist. Not a Pine indicator.

1. Download the [current branch ZIP](https://github.com/NGerasimoB/tv-line/archive/refs/heads/main.zip) and extract it, or run:

   ```sh
   git clone --depth 1 https://github.com/NGerasimoB/tv-line.git
   ```

2. Copy the contents of each selected source into its destination under `~/.codex/skills/` (Windows: `%USERPROFILE%\.codex\skills\`). Use `CODEX_HOME/skills` if configured. Paths start at the checkout root; `.` means the root without `.git`.

| Source | Folder under skills | Purpose |
|---|---|---|
| `.` | [tv-line](./SKILL.md) | Plot analyst targets and unusual options volume on TradingView charts. |

## Verify, update and uninstall

- Check `skills/tv-line/SKILL.md`. In a fresh Codex chat select `$tv-line` and ask what inputs it needs without running it. Verify it appears in the picker and describes its inputs.
- Download a fresh copy or run `git pull --ff-only` in a clean clone. Save local edits outside the skills directory and replace only mapped folders.
- Remove only the installed folders from `skills` to uninstall. Start a new chat.

## Changes · 2026.12.13

Kept v2.1 calculations and documented full-package updates.

## Credits and licensing

[NGerasimoB](https://github.com/NGerasimoB) · No package-wide license is specified. Third-party components keep their own terms.
