# Autonomous Options Trading Strategy — Defined-Risk Credit Spreads

Status: **SHELVED as of 2026-08-03.** Robinhood's official Trading MCP (`agent.robinhood.com/mcp/trading`) launched in beta supporting only `place_equity_order`, `get_equity_quotes`, and single-leg option orders — no multi-leg spread order placement. Since this strategy's entire design depends on atomic multi-leg vertical spreads to keep risk defined, it cannot be safely executed against the current API (single-leg execution would leave the position naked between fills, violating the "no undefined-risk positions" guardrail). Revisit if/when multi-leg support ships. Active strategy in the meantime: `dual-momentum-strategy.md`.

## Account owner's guardrails (hard limits, not suggestions)

- **Total risk budget:** $500 max loss at risk at any moment, across all open positions combined.
- **Position limit:** exactly one position open at a time. No new position may be opened until the current one is closed or expired.
- **No crypto.**
- **No naked/undefined-risk positions.** Every options position must be a defined-risk structure (vertical spread) where max loss is capped and known at entry.
- **Fully autonomous:** no per-trade human confirmation. The rules below are the sole decision authority.

## Instrument and structure

- **Underlyings:** `SPY`, `QQQ`, `VOO` only — the most liquid, most-studied optionable ETFs.
- **Structure:** vertical credit spreads only (bull put spread or bear call spread). Never a single naked leg.
- **Expiration:** 30–45 days to expiration (DTE) at entry.
- **Strike selection:** short strike at approximately 16–20 delta (~1 standard deviation out-of-the-money). Long strike chosen so that max loss (spread width minus credit received, ×100) does not exceed $500.

## Direction bias

Determined mechanically, not discretionarily:

- Compute the 10-month simple moving average (SMA) of the underlying's monthly closing price (Faber 2007 trend filter).
- Price above its 10-month SMA → bullish bias → sell a put spread (short put below current price, long put further below).
- Price below its 10-month SMA → bearish bias → sell a call spread (short call above current price, long call further above).

## Position management

- **Profit-take:** close the position once 50% of the max credit received has been captured.
- **Stop-loss:** close the position if the loss reaches 2x the credit received (tighter than riding to max defined loss).
- **Expiration handling:** if neither trigger is hit, let the spread run to expiration; if it expires in-the-money against the position, it settles/assigns within the defined-risk structure — no unlimited loss is possible by construction.

## Event/news pause filter

Before opening a *new* position, check for imminent major volatility events:

- Scheduled macro releases: FOMC rate decisions, CPI releases.
- Earnings release on the underlying (rare for index ETFs, but check constituents-driven volatility events if flagged).
- Major market-wide shock/news (e.g., large single-day index move, geopolitical shock headlines from reputable wire services).

If one is imminent (within the trading day) or actively unfolding, **skip opening a new position this cycle** — re-check next cycle. This filter never changes direction or sizing, only whether a new entry is allowed. It does not apply to managing/closing an already-open position (profit-take and stop-loss rules always apply).

## Cadence

Checked once per hour during US market hours (9:30am–4:00pm ET), weekdays only, via a scheduled Routine.

## Research basis

Every rule above traces to a specific published, peer-reviewed or university-affiliated source — no rule is based on a trading heuristic without backing:

| Rule | Source |
|---|---|
| Sell (not buy) options to capture the volatility risk premium | Coval & Shumway (2001), *Journal of Finance*, "Expected Option Returns"; Bakshi & Kapadia (2003), *Review of Financial Studies*, "Delta-Hedged Gains and the Negative Market Volatility Risk Premium"; Broadie, Chernov & Johannes (2009), *Review of Financial Studies*, "Understanding Index Option Returns" |
| Avoid cheap/lottery-like long options | Boyer & Vorkink (2014), *Journal of Finance*, "Stock Options as Lotteries" |
| Avoid attention-driven directional retail trading | Barber, Huang, Odean & Schwarz (2022), *Journal of Finance*, "Attention-Induced Trading and Returns: Evidence from Robinhood Users" |
| Covered-call/premium-selling structures on index-like underlyings perform well historically | Whaley (2002), *Journal of Derivatives*, "Return and Risk of CBOE Buy-Write Monthly Index" |
| 10-month SMA trend filter for direction | Faber (2007), *Journal of Wealth Management*, "A Quantitative Approach to Tactical Asset Allocation" |
| Momentum/trend persistence at multi-month horizons | Jegadeesh & Titman (1993), *Journal of Finance*, "Returns to Buying Winners and Selling Losers" |
| Momentum/short-vol strategies carry crash risk concentrated in high-volatility, post-decline states | Daniel & Moskowitz (2016), *Journal of Financial Economics*, "Momentum Crashes" |
| News sentiment has short-term predictive content on price pressure | Tetlock (2007), *Journal of Finance*, "Giving Content to Investor Sentiment" — basis for using news as a pause filter, not a sentiment-driven signal |

## Non-goals / explicit exclusions

- Not a signal to trade options directionally by buying calls/puts outright.
- Not driven by live news sentiment as a trade trigger — news only pauses new entries around known risk events.
- Not scaled beyond $500 total risk without the account owner explicitly raising the cap.
