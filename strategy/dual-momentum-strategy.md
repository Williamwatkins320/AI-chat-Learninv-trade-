# Autonomous Equity Trading Strategy — Dual Momentum ETF Rotation

Status: **STOPPED 2026-12-27** — account owner decided to go options-only (see `long-options-strategy.md` and `intraday-credit-spread-strategy.md`). Do not run the monthly rebalance prompt or `run_rebalance.bat`/`run_rebalance_retry.bat` again; disable or delete those Task Scheduler entries. The existing ETF positions need to be sold (see `local-execution-runbook.md`'s liquidation prompt) to free the capital for the options strategies — this file is kept for history and so the liquidation prompt has something to read, not because the strategy is still running. Previously **ACTIVE**, approved by account owner on 2026-08-03. Was executed via the `robinhood-trading` MCP server, `place_equity_order` / `get_equity_quotes`, from the account owner's **local** Claude Code session.

## Account owner's guardrails (hard limits, not suggestions)

- **Per-position cap:** $100 per ETF position.
- **Daily/per-rebalance cap:** $500 deployed total (up to 5 positions).
- **No crypto, no options, no leverage, no margin, no shorting.**
- **Fully autonomous:** no per-trade human confirmation. The rules below are the sole decision authority.

## Universe

`VOO`, `VTI`, `QQQ`, `SCHD`, `IWM` (broad equity ETFs), plus `BND` as the designated risk-off/cash-substitute asset.

## Signal (mechanical, computed monthly)

1. **Absolute momentum / trend filter (Faber 2007):** An equity ETF is only eligible to buy if its price is above its own 10-month simple moving average. If none qualify, that period's allocation goes to `BND` instead.
2. **Relative momentum (Jegadeesh & Titman 1993):** Among eligible ETFs, rank by trailing 12-month total return. Buy the top-ranked 1–5 (as many as fit inside the $500 cap at $100 each).

## Rebalance mechanics

- **Cadence:** monthly (matches the horizon actually tested in the source papers — not a daily/hourly signal).
- **Position sizing:** $100 per selected ETF (fractional shares via Robinhood if the position size doesn't divide evenly into whole shares).
- **Rebalance action:** sell any currently-held ETF that has dropped out of the top rank or fallen below its 10-month SMA; buy the newly-qualifying ETF(s) with freed + available capital, subject to the $500 total cap.
- **Crash mitigation (Daniel & Moskowitz 2016):** After a >10% drawdown in the broad market (`VOO`) over the trailing 3 months, halve new position sizes ($50 instead of $100) until volatility normalizes.

## Event/news pause filter

Before opening a *new* position at the monthly check, verify no major imminent macro event (FOMC, CPI) is scheduled for the trade day itself; if so, execute the rebalance the next trading day instead. Pure timing pause — never changes which ETF is selected.

## Logging

Every rebalance decision (buy/sell/hold + reasoning, computed SMA/momentum values) gets appended to `strategy/trade_log.jsonl`.

## Research basis

| Rule | Source |
|---|---|
| Relative momentum ranking, 3–12 month horizon | Jegadeesh & Titman (1993), *Journal of Finance*, "Returns to Buying Winners and Selling Losers" |
| Diversified, broad-market ETF universe rather than single-stock picking | Fama & French (1992), *Journal of Finance*, "The Cross-Section of Expected Stock Returns" |
| 10-month SMA absolute trend filter | Faber (2007), *Journal of Wealth Management*, "A Quantitative Approach to Tactical Asset Allocation" |
| Momentum strategies carry crash risk concentrated in high-volatility, post-decline states | Daniel & Moskowitz (2016), *Journal of Financial Economics*, "Momentum Crashes" |
| News as a timing pause, not a sentiment-driven signal | Tetlock (2007), *Journal of Finance*, "Giving Content to Investor Sentiment" |

## Non-goals / explicit exclusions

- Not driven by live news sentiment as a trade trigger.
- Not options, not leveraged/inverse funds, not single stocks.
- Not scaled beyond $500/rebalance without the account owner explicitly raising the cap.
- Not executed from a cloud-scheduled Routine — the `robinhood-trading` server's OAuth cannot complete in that environment (see `local-execution-runbook.md` for why and how this runs instead).
