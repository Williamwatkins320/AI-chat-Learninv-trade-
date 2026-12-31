# Long Options Strategy — Directional Calls/Puts

Status: **ACTIVE, primary strategy as of 2026-12-27, capital available as of 2026-12-29.** The account owner stopped `dual-momentum-strategy.md` and went options-only (this strategy plus `intraday-credit-spread-strategy.md`). Designed at the account owner's explicit, repeated, fully-informed insistence on 2026-12-27, after the research below was disclosed multiple times across this project. Executed via the `robinhood-trading` MCP server's single-leg option order support, from the account owner's **local** Claude Code session (same reason as the ETF strategy: OAuth can't complete in a cloud session).

**Capital status:** the ETF positions were sold and the account owner confirmed cash settled 2026-12-29. Still verify the actual current settled-cash figure via `get_portfolio` before each trade rather than assuming exactly $500 — sale proceeds can differ slightly from the original cost basis.

## Explicit disclosure — read before touching this file

This strategy is built **against** the weight of the evidence gathered elsewhere in this project, not because of it. The project's own standing rule was "only trade based on university/professional research." No paper found during this project's research supports buying options outright as a positive-expected-value strategy for a retail account:

- **Boyer & Vorkink (2014)**, *Journal of Finance* — cheap, high-skew, deep-OTM options have returns 10–50% *lower per week* than low-skew options, after risk adjustment. The market systematically overprices the "lottery ticket" payoff.
- **Coval & Shumway (2001)**, *Journal of Finance* — even a risk-neutral at-the-money straddle loses ~3%/week on average; the premium flows structurally to sellers, not buyers.
- **Bakshi & Kapadia (2003)**, *Review of Financial Studies* — a persistently negative volatility risk premium: option buyers overpay for the optionality they receive, most severely exactly when they're most eager to buy (high-volatility periods).
- **Barber, Huang, Odean & Schwarz (2022)**, *Journal of Finance* — a study of this exact platform's users: intense retail buying (options included) forecasts -4.7% average abnormal return over the next 20 days.

The risk-mitigations below (liquid underlyings, near-the-money strikes, position caps, stop-losses) reduce exposure to the *worst* documented version of this effect — they do not flip the sign of the expected return. This file exists because the account owner chose to proceed anyway, on their own money, after that was made clear.

## Guardrails

- **Total risk budget:** $500 max — same number already agreed for options exposure earlier in this project, **shared with `intraday-credit-spread-strategy.md` and `intraday-momentum-options-strategy.md`**. Max loss on a long option is capped at premium paid, so $500 total premium at risk across open positions, across all three strategies, is the hard ceiling.
- **Position limit:** one options position open at a time, across all three strategies combined, not one per strategy.
- **No naked short options, no spreads** (this is long-only, single-leg, by design and by what the API supports).
- **No crypto** (unrelated to this file — TextToQuant has no options support at all; this runs entirely through Robinhood).
- **Fully autonomous**, consistent with every other strategy in this repo: no per-trade human confirmation once live.

## Underlying and contract selection

- **Underlyings:** `SPY`, `QQQ` only — the most liquid US options markets, to avoid the widest bid-ask spreads and the most extreme skew premiums documented in Boyer & Vorkink.
- **Strike:** near-the-money (delta roughly 0.40–0.60) — explicitly avoiding deep out-of-the-money contracts, which is where the lottery-premium effect in the research is strongest.
- **Expiration:** 30–45 days to expiration at entry — avoids 0DTE/weekly gamma-lottery contracts, which carry the most extreme version of the skew-overpricing effect.

## Direction signal (reused from the ETF strategy, not invented new)

- Compute the same 10-month SMA trend filter and 12-month relative momentum used in `dual-momentum-strategy.md`, on `SPY` and `QQQ`.
- Price above its 10-month SMA and positive 12-month momentum → buy a call.
- Price below its 10-month SMA and negative 12-month momentum → buy a put.
- Mixed/ambiguous signal (e.g., above SMA but negative momentum) → no trade this cycle.

## Mandatory pre-trade Monte Carlo check

Before placing any order, run `strategy/scripts/monte_carlo_check.py` (1000 simulated price paths, Black-Scholes repriced along each path using the live spot price, live implied volatility, and the contract's live volume/open interest pulled from `robinhood-trading` immediately beforehand - never cached or remembered values). It reports win rate, mean/median P&L, 5th/95th percentile outcomes, and a liquidity flag if volume/open interest is too thin for a fair fill.

- If the liquidity flag reads `THIN`, skip the trade regardless of what the simulation shows - a bad fill can erase any theoretical edge.
- Log the full simulation output to `strategy/trade_log.jsonl` alongside the trade decision, win or skip - this is informational for this strategy (the account owner already chose to proceed with long options knowing the research shows negative average returns), not a gate that overrides the signal.

## Position management

- **Stop-loss:** close at 50% loss of premium paid.
- **Profit-take:** close at 100% gain on premium paid.
- **Time exit:** close at 7 days to expiration regardless of P&L, to avoid theta decay and assignment risk in the final week.

## Cadence

New entries are considered monthly, same cadence as the ETF strategy, reusing the same signal computation pass. **Exiting an open position is checked far more often** - `run_options_scan.bat` (see the runbook) checks every 15 minutes during market hours and closes a position the moment it hits its stop-loss, profit-take, or time exit, rather than waiting for the next monthly check.

## Logging

Every decision (buy/hold/close + the SMA/momentum values and option Greeks behind it) appended to `strategy/trade_log.jsonl`, same file as the ETF strategy, tagged `"strategy": "long_options"` to distinguish entries.
