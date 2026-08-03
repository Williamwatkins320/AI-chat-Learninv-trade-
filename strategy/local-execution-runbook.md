# Local Execution Runbook

## Why local, not cloud

The `robinhood-trading` MCP server requires an interactive OAuth browser sign-in. Cloud/remote Claude Code sessions (including Claude Code on the web) cannot complete that handshake — confirmed structurally unavailable, not just a one-off connection issue. The account owner's local Claude Code CLI session already completed this OAuth flow successfully. Given the dual-momentum strategy only rebalances monthly, running it locally (manually, once a month) is far simpler than building cloud infrastructure around a capability that doesn't work there.

## What to run, once a month

In your local, already-authenticated Claude Code session (in this repo), paste:

```
Read strategy/dual-momentum-strategy.md and strategy/config.json for the approved trading strategy and its rules. Using the robinhood-trading MCP server:
1. Get current quotes for VOO, VTI, QQQ, SCHD, IWM, BND.
2. Compute each equity ETF's 10-month SMA and trailing 12-month return (fetch historical prices as needed).
3. Apply the strategy's absolute momentum (SMA trend filter) and relative momentum (12-month return rank) rules to determine this month's target positions.
4. Compare to current holdings (get_portfolio). Sell anything that no longer qualifies; buy newly-qualifying ETFs, at $100/position, capped at $500 total deployed this rebalance (or $50/position if the crash-mitigation trigger is active).
5. Before buying, check whether a major FOMC or CPI release is scheduled today — if so, wait a day and re-run.
6. Append a record of every decision (buy/sell/hold + the SMA/momentum values behind it) to strategy/trade_log.jsonl.
7. Commit the updated trade_log.jsonl.
```

## First-time setup checklist (before the first real rebalance)

- [x] Confirm `robinhood-trading` shows `✔ Connected` via `/mcp` in the local session.
- [x] Confirm the dedicated Agentic trading account (the account Robinhood's MCP actually trades in — separate from your primary account) is funded with at least $500.
- [x] Do a dry run: ask the local session to compute this month's target positions *without* placing orders, and review the output before letting it trade for real.

First live rebalance executed 2026-08-03: $100 each of VOO, VTI, QQQ, SCHD, IWM ($500 total), all 5 passed the trend filter. See `strategy/trade_log.jsonl` for the full record.

## Automated execution (Windows Task Scheduler)

Going forward, this runs unattended via two scheduled batch scripts on the account owner's local machine (`C:\Users\Will\AI-chat-Learninv-trade-`), invoking `claude -p "..." --dangerously-skip-permissions` — non-interactive, no confirmation prompts, real orders execute without a human present. This matches the account owner's explicit choice for full autonomy.

**Main rebalance — `run_rebalance.bat`, scheduled monthly (e.g. the 2nd of each month):**
```bat
@echo off
cd /d C:\Users\Will\AI-chat-Learninv-trade-
git pull origin main
claude -p "Read strategy/dual-momentum-strategy.md and strategy/config.json for the approved trading strategy. Using the robinhood-trading MCP server: get quotes for VOO, VTI, QQQ, SCHD, IWM, BND; compute each equity ETF's 10-month SMA and trailing 12-month return; apply the absolute momentum (SMA trend filter) and relative momentum (12-month rank) rules; compare to current holdings via get_portfolio; sell anything that no longer qualifies, buy newly-qualifying ETFs at $100/position capped at $500 total (or $50/position if the crash-mitigation trigger is active); check for a major FOMC or CPI release today and stop without trading if one is scheduled; otherwise place the orders; then use your file-edit tool (not bash) to append a full record of the decision and orders to strategy/trade_log.jsonl, and commit and push it." --dangerously-skip-permissions >> logs\rebalance_log.txt 2>&1
```

**Retry check — `run_rebalance_retry.bat`, scheduled the day after the main run:**
```bat
@echo off
cd /d C:\Users\Will\AI-chat-Learninv-trade-
git pull origin main
claude -p "Read strategy/dual-momentum-strategy.md and strategy/config.json. Check the most recent entry in strategy/trade_log.jsonl and compare it against actual current holdings via get_portfolio. If holdings already match that entry's intended allocation, do nothing except append a short confirmation entry to trade_log.jsonl noting no action was needed, then commit and push. If holdings do NOT match (some order from the prior run failed to fill), re-run the full rebalance procedure exactly once to close the gap: refetch quotes/signals, buy whatever positions are still short of target within the $500 cap (or $50/position if crash-mitigation is active), check the FOMC/CPI pause filter, place only the orders needed to reach target, then append the outcome to strategy/trade_log.jsonl (clearly marked as a retry) and commit and push. Do not schedule or attempt any further retries beyond this single pass, even if it still doesn't match afterward — just log that clearly and stop." --dangerously-skip-permissions >> logs\rebalance_log.txt 2>&1
```

The retry is idempotent by design: it re-runs the same target-vs-actual comparison the main script uses, so it's a no-op if everything already filled, and only trades the gap otherwise. It never retries more than once — a persistent failure (expired OAuth token, empty account, etc.) needs human attention, not repeated unattended attempts.

**Known gap:** neither script currently verifies the market was actually open when it ran (holidays, Task Scheduler misfires on a weekend). Check `logs\rebalance_log.txt` and the Robinhood app periodically — failures are logged but nothing actively alerts the account owner.

## Optional: a monthly reminder

The cloud session that designed this strategy can't execute trades, but it *can* still send a scheduled text reminder as a secondary check — useful as a backstop to actually go look at `logs\rebalance_log.txt` even though execution itself is automated. Say the word if you want that set up.
