# Local Execution Runbook

## Why local, not cloud

The `robinhood-trading` MCP server requires an interactive OAuth browser sign-in. Cloud/remote Claude Code sessions (including Claude Code on the web) cannot complete that handshake — confirmed structurally unavailable, not just a one-off connection issue. The account owner's local Claude Code CLI session already completed this OAuth flow successfully. Given the dual-momentum strategy only rebalances monthly, running it locally (manually, once a month) is far simpler than building cloud infrastructure around a capability that doesn't work there.

## Strategy pivot (2026-12-27) — stopping the ETF strategy, going options-only

The account owner decided to stop `dual-momentum-strategy.md` and run `long-options-strategy.md` and `intraday-credit-spread-strategy.md` only. Two things need to happen locally to actually make this real — a decision in chat doesn't move money:

**1. Disable the ETF rebalance automation first**, or next month's scheduled run will just re-buy ETFs with whatever cash is sitting in the account, undoing the pivot. In Windows Task Scheduler, disable or delete the triggers for `run_rebalance.bat` and `run_rebalance_retry.bat` (the "What to run, once a month" and "Automated execution" sections below are kept for historical reference only — do not run them again).

**2. Sell the existing ETF positions to actually free the $500.** Run this in your local, already-authenticated Claude Code session:
```
Read strategy/dual-momentum-strategy.md and strategy/config.json. The account owner has decided to stop this strategy and go options-only. Using the robinhood-trading MCP server: check get_portfolio for the current ETF positions (VOO, VTI, QQQ, SCHD, IWM, and BND if held). Sell every one of them to close - confirm each fill via get_portfolio before moving to the next, and do not place any new ETF buy orders. Use your file-edit tool (not bash) to append a full record of each sale (ticker, shares, price, proceeds) to strategy/trade_log.jsonl tagged "strategy": "dual_momentum_etf_rotation", "action": "strategy_pivot_liquidation", and commit and push it. Report back the total cash proceeds, and note explicitly that equity sales typically settle T+1 - the cash may show as buying power immediately but won't be settled cash (which intraday-credit-spread-strategy.md's good-faith-violation rule requires) until the next business day.
```

Once that's run and you've confirmed via `get_portfolio` that the cash has actually settled, come back and tell me explicitly — only then should the capital-blocked gates on the two options strategies be lifted (their configs and the live-run prompts below are written to require that explicit confirmation, not just the decision to pivot).

**3. Set up the options scan automation**, since these are now the primary strategies — `run_long_options_scan.bat` and `run_credit_spread_scan.bat` further down are documented but, per the setup audit, not yet actually created as Task Scheduler entries on your machine.

## What to run, once a month (STOPPED 2026-12-27 — kept for reference, do not run)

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

## Automated execution (Windows Task Scheduler) (STOPPED 2026-12-27 — kept for reference, disable these triggers)

This ran unattended via two scheduled batch scripts on the account owner's local machine (`C:\Users\Will\AI-chat-Learninv-trade-`), invoking `claude -p "..." --dangerously-skip-permissions` — non-interactive, no confirmation prompts, real orders execute without a human present. This matches the account owner's explicit choice for full autonomy.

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

**Capital status (updated 2026-12-30):** this is now a primary strategy, but a live dry run on 2026-12-30 found the account holding only $0.12, not the expected ~$500 — the "cash is settled" claim turned out to be premature. The account owner reports the ETF-sale proceeds are in transfer and expected to post around 2026-12-31. Do not trust a verbal "it's settled" claim again — the live-run prompt below checks the actual current figure via `get_portfolio` before doing anything, and skips the trade if settled cash isn't really there.

**Dry run first (do not skip):**
```
Read strategy/long-options-strategy.md and strategy/long-options-config.json. Using the robinhood-trading MCP server, compute the current SMA trend filter and 12-month momentum signal for SPY and QQQ (same method as the ETF strategy). For any underlying with a clear bullish or bearish signal, identify the specific near-the-money (delta 0.40-0.60) option contract at 30-45 DTE that would be bought. Check current holdings via get_portfolio for any existing long-options positions needing a stop-loss/profit-take/time-exit check. Tell me exactly what you would buy/sell and why — do NOT place any orders yet.
```

**Live run, once reviewed and approved:**
```
Read strategy/long-options-strategy.md and strategy/long-options-config.json for the approved strategy and its rules. Using the robinhood-trading MCP server: check get_portfolio for current settled cash and any existing long_options or intraday_credit_spread position (they share one budget and a one-position-at-a-time limit across both - check both). If clear, compute the SMA trend filter and 12-month momentum signal for SPY and QQQ; for a clear signal, identify a near-the-money (delta 0.40-0.60) call (bullish) or put (bearish) at 30-45 DTE. Before placing any order, run strategy/scripts/monte_carlo_check.py with that contract's live spot price, implied volatility, days to expiration, strike, premium, volume, and open interest (long_call or long_put mode, --stop-loss-pct 50 --profit-take-pct 100 --time-exit-dte 7). If the liquidity flag reads THIN, skip the trade. Otherwise, buy it, sized within the confirmed settled cash and the one-position-at-a-time limit; for any existing position, close it if it has hit the 50% stop-loss, the 100% profit-take, or is within 7 days of expiration. Then use your file-edit tool (not bash) to append a full record of the decision (including the option Greeks/contract details and the full monte_carlo_check.py output) to strategy/trade_log.jsonl tagged "strategy": "long_options", and commit and push it.
```

**Entries automated too (confirmed 2026-12-30, account owner's explicit request):** `run_long_options_entry.bat`, registered as a Task Scheduler entry firing once daily at 9:35am ET, weekdays (signal is the same monthly-style SMA/momentum computation as the ETF strategy - checking more than once a day doesn't add information, just risk). It checks settled cash and that neither options strategy already has a position open before doing anything, skips cleanly and logs why if cash isn't settled or the signal is unclear or liquidity is thin, and otherwise opens the position and logs it. Same `REBALANCE_STATUS`/failure-popup pattern as the scan scripts, plus a second popup specifically when a trade is actually opened (tagged `entry_opened` in the log), so it's visible on the PC screen the moment it happens, not just in the log file.

**No new position opens unattended without passing every one of these gates: settled cash confirmed live via `get_portfolio`, a clear signal, the Monte Carlo check, and a liquidity check.** If any of those fails, the script logs why and does nothing - it does not retry, force a trade, or guess.

## Position scanning — checking open options positions for exit triggers

Both options strategies have exit rules (stop-loss, profit-take, time exit) that can trigger at any point, not just when someone happens to ask. These scans check open positions against their own strategy's exit rules and close them if triggered - they do **not** open new positions, only monitor and exit existing ones. They run at **different frequencies** because the two strategies decay at very different speeds: `long_options` holds 30-45 DTE at entry, `intraday_credit_spread` holds same-day to within-the-week, so it needs tighter monitoring.

**Closing a spread/condor safely is the mirror image of opening one:** when opening, the protective long leg goes first so you're never naked. When closing, the danger is the opposite - if the long leg is sold first while the short leg is still open, you're left naked with the same uncapped risk. So on close: **buy back the short leg first, confirm it filled, and only then sell the long leg.** Never sell the long leg while a short leg is still outstanding.

**Reconciliation first, every scan:** before checking exit rules, compare what `trade_log.jsonl` believes is open against what `get_portfolio` actually shows. If a logged leg is missing from the account with no corresponding close logged (most likely cause: assignment, or a missed scan while the OAuth token was expired), **do not guess or auto-correct** - log the discrepancy in full detail and halt further action on that position until the account owner reviews it manually.

**Position matching for spreads:** `get_portfolio` has no concept of which legs form one condor/spread. Match legs together only by the `trade_id` logged in `trade_log.jsonl` at entry (every leg of a trade is logged together under one `trade_id` with its exact contract symbol) - never infer a grouping from strike/expiration proximity alone.

**`run_long_options_scan.bat`, Task Scheduler trigger set to repeat every 15 minutes during market hours (9:25am-4:00pm ET), Monday-Friday:**
```bat
@echo off
cd /d C:\Users\Will\AI-chat-Learninv-trade-
git pull origin main
claude -p "Read strategy/long-options-strategy.md and strategy/long-options-config.json. Using the robinhood-trading MCP server, check get_portfolio for any open long_options position (match it to its trade_log.jsonl entry first - do not guess which broker position is which; if a logged position is missing from get_portfolio with no corresponding close logged, halt and log the discrepancy for manual review instead of guessing). Close it if it has hit the 50%% stop-loss, the 100%% profit-take, or is within 7 days of expiration. If no position is open, or an open position doesn't meet any exit condition yet, do nothing except note that the check ran with no action needed. Use your file-edit tool (not bash) to append the outcome to strategy/trade_log.jsonl (tagged strategy long_options, action scan_no_action, scan_exit, or scan_halt_reconciliation_mismatch), and commit and push it. As the very last line of your output, print exactly REBALANCE_STATUS: OK if the check completed, or exactly REBALANCE_STATUS: FAILED if any error occurred." --dangerously-skip-permissions > logs\last_run.txt 2>&1
type logs\last_run.txt >> logs\long_options_scan_log.txt
findstr /C:"REBALANCE_STATUS: FAILED" logs\last_run.txt >nul
if %errorlevel%==0 (
    powershell -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Long options scan FAILED - check logs\long_options_scan_log.txt','Options Scan Alert',0,48)"
)
```

**`run_credit_spread_scan.bat`, Task Scheduler trigger set to repeat every 5 minutes during market hours (9:25am-4:00pm ET), Monday-Friday:**
```bat
@echo off
cd /d C:\Users\Will\AI-chat-Learninv-trade-
git pull origin main
claude -p "Read strategy/intraday-credit-spread-strategy.md and strategy/intraday-credit-spread-config.json. Using the robinhood-trading MCP server: find the most recent open intraday_credit_spread entry in trade_log.jsonl and its trade_id and leg contract symbols, then look up those exact symbols in get_portfolio. If a logged leg is missing from get_portfolio with no corresponding close logged, halt and log the discrepancy in full for manual review (likely assignment or a missed scan) - do not guess or auto-resolve, and do not attempt to sell any stock position that appears in its place. Otherwise check the position against its exit rules: close it if it has hit the 80%% profit-take, the stop-loss (~premium collected), the 3:20pm ET time exit, or if any short leg's delta has moved past roughly 0.90 (deep ITM, elevated assignment risk) - treat that last one as a priority close regardless of the other conditions. Close it safely by buying back the short leg(s) first, confirming that fill, and only then selling the long leg(s); never sell a long leg while its paired short leg is still open. If no position is open, or an open position doesn't meet any exit condition yet, do nothing except note that the check ran with no action needed. Use your file-edit tool (not bash) to append the outcome to strategy/trade_log.jsonl (tagged strategy intraday_credit_spread, action scan_no_action, scan_exit, scan_priority_close_assignment_risk, or scan_halt_reconciliation_mismatch), and commit and push it. As the very last line of your output, print exactly REBALANCE_STATUS: OK if the check completed, or exactly REBALANCE_STATUS: FAILED if any error occurred." --dangerously-skip-permissions > logs\last_run.txt 2>&1
type logs\last_run.txt >> logs\credit_spread_scan_log.txt
findstr /C:"REBALANCE_STATUS: FAILED" logs\last_run.txt >nul
if %errorlevel%==0 (
    powershell -Command "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.MessageBox]::Show('Credit spread scan FAILED - check logs\credit_spread_scan_log.txt','Options Scan Alert',0,48)"
)
```

Two separate Task Scheduler entries, same `REBALANCE_STATUS`/failure-popup pattern as the ETF rebalance script, so silence still means everything's fine. This closes the operational gap for the intraday credit spread strategy's exits, and gives the long-options strategy much faster exit response than waiting for the next monthly check.

**Actually registered (confirmed 2026-12-30):** both `.bat` files exist on disk at the repo root and both Task Scheduler entries (`LongOptionsScan` every 15 min, `CreditSpreadScan` every 5 min, weekdays 9:25am-4:05pm) are live — verified via `Get-ScheduledTaskInfo`, next run shows correctly. One real constraint: both are set to the default "run only when logged on" logon type, meaning the PC needs to stay logged in (locking the screen is fine, logging out is not) for them to fire. Before this date, neither of these existed as real scheduled tasks anywhere — a full `Get-ScheduledTask` audit of every non-Microsoft task on the machine found nothing related to this project at all, meaning no automation (not this, not the older ETF rebalance scripts) had ever actually been running unattended.

## Emergency kill switch — flatten everything now

If something looks wrong and you want to stop and close everything immediately, regardless of the normal exit rules, run this prompt yourself (don't wait for a scheduled scan):
```
Read strategy/long-options-strategy.md, strategy/long-options-config.json, strategy/intraday-credit-spread-strategy.md, and strategy/intraday-credit-spread-config.json. Using the robinhood-trading MCP server: check get_portfolio for every open position under either strategy, regardless of whether any exit rule has been hit. Close a long_options position with a simple sell to close. Close an intraday_credit_spread position safely, short leg first - confirm that fill before selling the long leg, never the reverse. If a short leg can't be bought back (rejected, no liquidity), stop and report it clearly rather than attempting a workaround; do not leave the long leg's sell order pending if the short leg is still open. Log every closure (or failure to close) in full detail to strategy/trade_log.jsonl tagged with the relevant strategy and action "kill_switch", and commit and push. Report back exactly what is now open, if anything, and why.
```
This is a prompt, not a script - deliberately not automated, so it only runs when you actually invoke it.

**Easiest way to fire it from your phone:** open the Claude app on your phone, in the session connected to this PC via Remote Control, and just type something clear like "kill switch" or "stop everything now." Any Claude session reading this file should recognize that as a request to run the exact prompt above immediately, without needing you to find or paste it yourself.

## Intraday credit spread / iron condor strategy — entries and exits both automated

See `strategy/intraday-credit-spread-strategy.md` for the full strategy and, critically, the leg-ordering safety rule (protective long leg first, confirmed filled, only then the short leg — never the reverse).

**Capital status (updated 2026-12-30):** this is now a primary strategy, but a live dry run on 2026-12-30 found the account holding only $0.12, not the expected ~$500 — the "cash is settled" claim turned out to be premature. The account owner reports the ETF-sale proceeds are in transfer and expected to post around 2026-12-31. Do not trust a verbal "it's settled" claim again — the live-run prompt below checks actual settled cash via `get_portfolio` before doing anything, and skips the trade if it isn't really there.

**Exiting an open position is now covered by `run_credit_spread_scan.bat` above** (every 5 minutes during market hours), which closes it safely (short leg first) when a profit-take, stop-loss, time-exit, or assignment-risk condition is hit.

**Opening a new position is automated too (confirmed 2026-12-30, account owner's explicit request):** `run_credit_spread_entry.bat`, registered as a Task Scheduler entry firing every 15 minutes during 9:25am-1:00pm ET, weekdays - stopping well before the 3:20pm time exit so a fresh position isn't opened with too little of the day left to work. It checks settled cash and that neither options strategy already has a position open before doing anything, skips cleanly and logs why if cash isn't settled, no setup is clear, or liquidity is thin, and otherwise opens the spread/condor (long leg first, confirmed filled, then the short leg) and logs it under one `trade_id`. Same `REBALANCE_STATUS`/failure-popup pattern as the scan script, plus a second popup specifically when a trade is actually opened (tagged `entry_opened`), visible on the PC screen the moment it happens.

**No new position opens unattended without passing every one of these gates: settled cash confirmed live via `get_portfolio`, a clear setup, the Monte Carlo check, and a liquidity check.** If any of those fails, the script logs why and does nothing - it does not retry, force a trade, or guess.

**Dry run first:**
```
Read strategy/intraday-credit-spread-strategy.md and strategy/intraday-credit-spread-config.json. Using the robinhood-trading MCP server, check SPY's current price and implied volatility/options chain to estimate the expected move. Check current holdings via get_portfolio for any existing intraday_credit_spread or long_options position (they share the same $500 budget and one-position-at-a-time limit). If no position is open and conditions suggest a credit spread or iron condor (strikes outside the expected move), describe exactly which contracts you'd buy for the protective leg(s) first, then which you'd sell for the short leg(s) second, and the expected credit/collateral. If a position is already open, check it against the profit-take, stop-loss, and 3:20pm ET time exit rules. Do NOT place any orders yet.
```

**Live run** follows the same structure but actually places orders: before buying anything, check `get_portfolio` for **settled cash** specifically (using proceeds that haven't settled yet to open a new position is a good-faith violation; options generally settle T+1). **Correction (2026-12-31): this account's actual type is `limited_margin`, not a plain cash account as earlier assumed — PDT rules DO apply.** Also count real same-day round trips across all three options strategies combined over the trailing 5 trading days before opening; skip if that count is already at 3. If settled cash is insufficient, skip the entry and log why, regardless of what total buying power shows. Otherwise, run `strategy/scripts/monte_carlo_check.py` (iron_condor/put_credit_spread/call_credit_spread mode) with the live spot price, implied volatility, days/hours to the exit checkpoint, the candidate strikes, the net credit, and live volume/open interest. If the liquidity flag reads THIN, or the simulated win rate is materially below what the strike selection was supposed to imply, skip the trade. Otherwise: buy and confirm the fill of each protective long leg before selling the corresponding short leg, never the reverse, and if a short leg fails to fill, stop and hold the long leg alone rather than retrying. Log the full monte_carlo_check.py output, the settled-cash check, and the trade outcome — all under one shared `trade_id` covering every leg — to `strategy/trade_log.jsonl` tagged `"strategy": "intraday_credit_spread"` and commit and push.

## Intraday momentum options strategy — same-day calls/puts, added 2026-12-31

See `strategy/intraday-momentum-options-strategy.md` for the full strategy, research basis (Gao, Han, Li & Zhou 2018, "Market Intraday Momentum," *Journal of Financial Economics*), and its honest limits.

Built at the account owner's explicit request to react to intraday SPY moves the same day, rather than waiting for `long-options-strategy.md`'s once-daily, multi-month signal. Always same-day (0DTE) contracts, closed by 3:50pm ET regardless of P&L.

**Entries:** `run_intraday_momentum_entry.bat`, registered as a Task Scheduler entry firing every 15 minutes, 10:00am-2:30pm ET, weekdays — skips the noisy first 30 minutes after open and stops early enough that a fresh position has the rest of the session to work before the 3:50pm time exit. Checks settled cash, the shared one-position limit across all three strategies, and a live PDT day-trade count before doing anything; computes SPY's open-to-now return and judges its significance against live implied volatility; runs the same `monte_carlo_check.py` process (1000 sims) as the other two strategies before ever placing an order.

**Exits:** `run_intraday_momentum_scan.bat`, registered every 5 minutes, 9:25am-4:05pm ET, weekdays — same cadence as `run_credit_spread_scan.bat`, since this is also a same-day strategy that decays fast.

**No new position opens unattended without passing every gate: settled cash, the shared position limit, the PDT count, a significant momentum signal, and the Monte Carlo check.** Same no-retry, no-guessing standard as the other two strategies.
