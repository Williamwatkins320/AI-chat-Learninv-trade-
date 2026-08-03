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

- [ ] Confirm `robinhood-trading` shows `✔ Connected` via `/mcp` in the local session.
- [ ] Confirm the dedicated Agentic trading account (the account Robinhood's MCP actually trades in — separate from your primary account) is funded with at least $500.
- [ ] Do a dry run: ask the local session to compute this month's target positions *without* placing orders, and review the output before letting it trade for real.

## Optional: a monthly reminder

This cloud environment can't execute the trade, but it *can* send a scheduled text reminder (no MCP/brokerage access needed for that) nudging you to go run the runbook locally. Say the word if you want that set up.
