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
claude -p "Read strategy/dual-momentum-strategy.md and strategy/config.json for the approved trading strategy. Using the robinhood-trading MCP server: get quotes for VOO, VTI, QQQ, SCHD, IWM, BND; compute each equity ETF's 10-month SMA and trailing 12-month return; apply the absolute momentum (SMA trend filter) and relative momentum (12-month rank) rules; compare to current holdings via get_portfolio; sell anything that no longer qualifies, buy newly-qualifying ETFs at $100/position capped at $500 total (or $50/position if the crash-mitigation trigger is active); check for a major FOMC or CPI release today and stop without trading if one is scheduled; otherwise place the orders; then use your file-edit tool (not bash) to append a full record of the decision and orders to strategy/trade_log.jsonl, and commit and push it. As the very last line of your output, print exactly REBALANCE_STATUS: OK if everything succeeded (including the case where it correctly skipped trading due to the event pause filter), or exactly REBALANCE_STATUS: FAILED if any error occurred (order rejected, MCP disconnected, insufficient funds, git push failed, etc)." --dangerously-skip-permissions > logs\last_run.txt 2>&1
type logs\last_run.txt >> logs\rebalance_log.txt
findstr /C:"REBALANCE_STATUS: FAILED" logs\last_run.txt >nul
if %errorlevel%==0 (
    powershell -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Monthly ETF rebalance FAILED - check logs\rebalance_log.txt','Rebalance Alert',0,48)"
)
```

**Retry check — `run_rebalance_retry.bat`, scheduled the day after the main run:**
```bat
@echo off
cd /d C:\Users\Will\AI-chat-Learninv-trade-
git pull origin main
claude -p "Read strategy/dual-momentum-strategy.md and strategy/config.json. Check the most recent entry in strategy/trade_log.jsonl and compare it against actual current holdings via get_portfolio. If holdings already match that entry's intended allocation, do nothing except append a short confirmation entry to trade_log.jsonl noting no action was needed, then commit and push. If holdings do NOT match (some order from the prior run failed to fill), re-run the full rebalance procedure exactly once to close the gap: refetch quotes/signals, buy whatever positions are still short of target within the $500 cap (or $50/position if crash-mitigation is active), check the FOMC/CPI pause filter, place only the orders needed to reach target, then append the outcome to strategy/trade_log.jsonl (clearly marked as a retry) and commit and push. Do not schedule or attempt any further retries beyond this single pass, even if it still doesn't match afterward — just log that clearly and stop. As the very last line of your output, print exactly REBALANCE_STATUS: OK if holdings now match target (whether or not any retry trade was needed), or exactly REBALANCE_STATUS: FAILED if holdings still don't match after this pass, or any error occurred." --dangerously-skip-permissions > logs\last_run.txt 2>&1
type logs\last_run.txt >> logs\rebalance_log.txt
findstr /C:"REBALANCE_STATUS: FAILED" logs\last_run.txt >nul
if %errorlevel%==0 (
    powershell -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('ETF rebalance retry FAILED - manual attention needed, check logs\rebalance_log.txt','Rebalance Alert',0,48)"
)
```

The retry is idempotent by design: it re-runs the same target-vs-actual comparison the main script uses, so it's a no-op if everything already filled, and only trades the gap otherwise. It never retries more than once — a persistent failure (expired OAuth token, empty account, etc.) needs human attention, not repeated unattended attempts.

**True zero-interaction design:** both scripts check only their own run's isolated output (`logs\last_run.txt`, overwritten each time) for the status marker, so a popup only appears when something actually failed — silence means everything worked. No routine "go check" reminder is needed; the account owner is only interrupted when the automation genuinely needs attention (most likely: the local OAuth token expired, which requires a human browser login to fix — no software, including this one, can do that step unattended).

**Known gap:** neither script currently verifies the market was actually open when it ran (holidays, Task Scheduler misfires on a weekend) — an off-hours run would likely surface as a `REBALANCE_STATUS: FAILED` popup (e.g. a quote/order error) rather than silently no-op, which is an acceptable false-positive alert rather than a silent miss.

## Long options strategy — separate from the ETF rebalance above

See `strategy/long-options-strategy.md` for the full disclosure before running this. This is built against the project's own research standard, at the account owner's explicit insistence, not because the research supports it.

**Dry run first (do not skip):**
```
Read strategy/long-options-strategy.md and strategy/long-options-config.json. Using the robinhood-trading MCP server, compute the current SMA trend filter and 12-month momentum signal for SPY and QQQ (same method as the ETF strategy). For any underlying with a clear bullish or bearish signal, identify the specific near-the-money (delta 0.40-0.60) option contract at 30-45 DTE that would be bought. Check current holdings via get_portfolio for any existing long-options positions needing a stop-loss/profit-take/time-exit check. Tell me exactly what you would buy/sell and why — do NOT place any orders yet.
```

**Live run, once reviewed and approved:**
```
Read strategy/long-options-strategy.md and strategy/long-options-config.json for the approved strategy and its rules. Using the robinhood-trading MCP server: compute the SMA trend filter and 12-month momentum signal for SPY and QQQ; for a clear signal, buy a near-the-money (delta 0.40-0.60) call (bullish) or put (bearish) at 30-45 DTE, sized within the $500 total premium cap and the one-position-at-a-time limit; for any existing position, close it if it has hit the 50% stop-loss, the 100% profit-take, or is within 7 days of expiration. Then use your file-edit tool (not bash) to append a full record of the decision (including the option Greeks/contract details) to strategy/trade_log.jsonl tagged "strategy": "long_options", and commit and push it.
```

This can be run manually alongside the monthly ETF rebalance, or added as a third Task Scheduler entry following the same pattern (batch script, `--dangerously-skip-permissions`, `REBALANCE_STATUS` marker, failure-only popup) once you've reviewed at least one manual dry run and are comfortable automating it too.
