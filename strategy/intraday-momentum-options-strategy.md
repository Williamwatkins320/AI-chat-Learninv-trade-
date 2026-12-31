# Intraday Momentum Options Strategy — Same-Day Calls/Puts

Status: **ACTIVE, added 2026-12-31** at the account owner's explicit request, to react to intraday moves the same day rather than waiting for `long-options-strategy.md`'s once-daily, multi-month signal. Executed via the `robinhood-trading` MCP server from the account owner's **local** Claude Code session (same OAuth reason as the other strategies).

## Research basis

**Gao, Han, Li & Zhou (2018), "Market Intraday Momentum," *Journal of Financial Economics* 129(2), 394-414.** Using SPY and other equity-index ETFs, they find the return from market open to a point partway through the session predicts the return over the *rest* of the session in the **same direction** (continuation, not reversal) — predictive power is strongest early in the day and documented across multiple intraday split points, not only the specific first-30/last-30-minute split the paper highlights as its cleanest result.

This strategy generalizes that finding into a rolling, repeated-all-day check: at each scan, compute SPY's return from today's open to right now, and treat a sufficiently large move as a same-direction signal for the remainder of the session (continuation → buy a call on a positive move, a put on a negative move — this is the same-day analogue of what the account owner called "catching the drop").

**Honest limits of this basis**, same spirit as `long-options-strategy.md`'s disclosure:
- The published result is strongest for the specific first-30-minutes-predicts-last-30-minutes split. Applying it as a rolling all-day signal, as the account owner asked for, is a reasonable generalization, not a literal replication of the paper's exact test.
- This does not override the separate, already-disclosed research in `long-options-strategy.md` showing that buying options outright is negative-expected-value on average (Boyer & Vorkink 2014, Coval & Shumway 2001, Bakshi & Kapadia 2003, Barber/Huang/Odean/Schwarz 2022). That disclosure still applies to every long call/put this strategy buys. The Monte Carlo gate below is the real backstop, not the momentum signal by itself.

## Guardrails

- **Total risk budget:** $500, **shared with `long-options-strategy.md` and `intraday-credit-spread-strategy.md`** — one position open at a time across *all three* strategies combined, not one per strategy. Check all three before opening any.
- **No naked short options, no spreads** — long-only, single-leg, same as `long-options-strategy.md`.
- **No crypto.**
- **Fully autonomous**, no per-trade human confirmation once live.
- **Day-trade count is a real, enforced gate here, not just documentation.** This account's live `get_accounts` type is `limited_margin` (confirmed 2026-12-31 — the docs previously, incorrectly, assumed a plain cash account), which **is** subject to Pattern Day Trader rules: 4+ same-day round trips in a rolling 5 business days triggers a PDT restriction once equity is below $25,000, which this $500 account always will be. Because this strategy is specifically designed to open and close same-day, every entry check must first pull actual recent trade activity (`get_account_activity` or equivalent) and count real same-day round trips across **all three strategies** combined over the trailing 5 trading days before opening a new one. If that count is already at 3, skip the entry and log why — do not open a 4th same-day round trip regardless of how good the signal looks.

## Underlying and contract selection

- **Underlying:** `SPY` only (most liquid, matches the cited research).
- **Strike:** near-the-money (delta roughly 0.40–0.60) — same reasoning as `long-options-strategy.md`: avoid the deep-OTM lottery-premium effect, which is strongest precisely where a fast momentum trade would be tempted to reach for leverage.
- **Expiration:** same-day (0DTE) only. A 30-45 DTE contract (as `long-options-strategy.md` uses) barely moves on an intraday swing — the whole point of this strategy is to respond with real gamma to a move that's supposed to resolve by today's close, so it only makes sense same-day.

## Signal

- Check every 15 minutes, 10:00am–2:30pm ET (skip the first 30 minutes of noisy open-auction pricing, and stop new entries by 2:30pm ET to leave enough of the session for the predicted continuation to actually play out before the close).
- Compute SPY's return from today's 9:30am open to right now.
- If that move is large enough to be a real signal rather than noise (use the live implied volatility to judge — a move that's small relative to the day's expected move by IV is noise, not signal), treat its direction as the forecast for the rest of the session: positive → buy a call, negative → buy a put.
- Ambiguous/too-small move → no trade this cycle, try again at the next 15-minute check.

## Mandatory pre-trade Monte Carlo check

Same process as the other two strategies, same script, same 1000 simulations: before placing any order, run `strategy/scripts/monte_carlo_check.py` (`long_call`/`long_put` mode, `--sims 1000`) with the contract's live spot price, live implied volatility, live volume/open interest, strike, and premium — never cached values.

- Because this is always a same-day (0DTE) contract, `--dte` must be expressed as a fraction of a 24-hour day (hours remaining to expiration / 24), exactly as documented in `monte_carlo_check.py`'s own usage example and enforced by its `--time-exit-hours` guard — never pass a whole-day `--dte` like `1` for a same-day contract.
- Use `--time-exit-hours` set to the hours remaining until 3:50pm ET (this strategy's hard time exit, below).
- If the liquidity flag reads `THIN`, or the simulated win rate doesn't support the trade, skip it and log why — same red-flag standard as `intraday-credit-spread-strategy.md`, not a rubber stamp of the momentum signal.

## Position management

- **Stop-loss:** close at 50% loss of premium paid.
- **Profit-take:** close at 100% gain on premium paid.
- **Time exit:** close by 3:50pm ET same day regardless of P&L — this is always a 0DTE contract, so there is no multi-day time exit to speak of.

## Cadence

- **Entries:** checked every 15 minutes, 10:00am–2:30pm ET, via `run_intraday_momentum_entry.bat`.
- **Exits:** checked every 5 minutes, 9:25am–4:05pm ET, via `run_intraday_momentum_scan.bat` — same frequency as `intraday-credit-spread-strategy.md`'s scan, since this strategy decays at the same same-day speed.

## Logging

Every decision appended to `strategy/trade_log.jsonl`, tagged `"strategy": "intraday_momentum_options"`, including the open-to-now return, the implied-volatility-based significance judgment, the day-trade-count check across all three strategies, and the full `monte_carlo_check.py` output.
