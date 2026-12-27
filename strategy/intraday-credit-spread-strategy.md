# Intraday SPY Credit Spread / Iron Condor Strategy

Status: **ACTIVE**, built 2026-12-27 at the account owner's request to approximate the "SPY bot test lab" artifact (a synthetic simulation built separately, not connected to real trading). Robinhood's `robinhood-trading` MCP server does not support multi-leg orders, so each spread is placed as two sequential single-leg orders, under a strict safety rule described below.

## Why this is different from the long-options strategy, and what's reused

Unlike `long-options-strategy.md` (directional, buying calls/puts), this strategy **sells** premium via credit spreads and iron condors — betting SPY stays inside a range rather than betting on direction. This actually has *more* academic support than buying options outright:

- **Whaley (2002)**, *Journal of Derivatives* — the CBOE BuyWrite (covered call) index earns near-equity returns with lower volatility, because option buyers overpay.
- **Coval & Shumway (2001)**, *Journal of Finance* — even a zero-beta straddle loses ~3%/week on average; the premium flows to sellers.
- **Bakshi & Kapadia (2003)**, *Review of Financial Studies* — a persistent negative volatility risk premium: implied volatility is systematically priced above realized volatility, which is exactly what a credit spread/condor seller collects.
- **Broadie, Chernov & Johannes (2009)**, *Review of Financial Studies* — put-writing strategies generate persistent excess returns versus the underlying.

This is a meaningfully different risk than the long-options strategy: defined-risk as long as the mandatory leg-ordering rule below is followed, but it requires continuous intraday attention rather than a monthly check-in (see "Operational gap," below).

## The non-negotiable safety rule: leg order

**The protective (long) leg is always bought first, and its fill is confirmed, before the short leg is ever sold.** This is not a preference — it is what keeps this strategy's risk capped at the premium paid, instead of exposing the account to an uncapped loss if a fill fails partway through:

1. Buy the protective long option (the wing of the spread/condor furthest from the money).
2. Confirm via `get_portfolio` or order status that the long leg actually filled.
3. Only then, sell the short option (the leg closer to the money that collects premium).
4. If the short leg fails to fill (rejected, price moved, insufficient buying power), **stop — do not retry indefinitely.** The position simply remains the long leg alone, which has the same capped risk (max loss = premium paid) as `long-options-strategy.md`. Log this outcome clearly; do not attempt to "fix" it by selling naked.

Selling the short leg before the long leg is filled is explicitly forbidden under this strategy, with no exception, regardless of what the signal or timing suggests.

## Guardrails

- **Total risk budget:** $500, shared with no other options strategy open at the same time (one position at a time, same as `long-options-strategy.md` — check both before opening either).
- **No naked short options ever**, enforced structurally by the leg-ordering rule above, not just by intention.
- **Underlying:** SPY only (most liquid US options market).
- **Structure:** put credit spread, call credit spread, or iron condor (both), each built from the leg-ordering rule above.
- **Collateral:** the short leg's margin requirement (strike width minus premium collected, Ă— 100 per contract) must fit within whatever remains of the $500 budget after the long leg's cost — confirm via `get_portfolio`/buying power before selling the short leg. At $500 total, this realistically allows one contract at a time.

## Strike selection

Pick strikes so the short leg sits outside a reasonable probability-of-touch band (the test-lab artifact used ~80%+ probability of staying out of the money as its bar) rather than guessing — pull implied volatility / options chain data via `robinhood-trading`'s quote tools to estimate the expected move, and set strikes outside that range.

## Expiration and cadence

Same-day (0DTE) or within the week, checked repeatedly through the trading day rather than once a month.

**Operational gap — not yet solved:** this cadence does not fit the monthly Task Scheduler pattern used for the ETF and long-options strategies. Running this live requires a session actively checking positions multiple times during market hours, every trading day. This has not been built yet and needs its own decision before this strategy can run unattended — see the runbook.

## Mandatory pre-trade Monte Carlo check

Before buying the protective long leg, run `strategy/scripts/monte_carlo_check.py` (1000 simulated SPY price paths, Black-Scholes repriced along each path using the live spot price, live implied volatility, and live volume/open interest for the specific strikes under consideration - never cached values). It reports win rate, mean/median P&L, 5th/95th percentile outcomes, and a liquidity flag.

- If the liquidity flag reads `THIN`, skip the trade - this strategy depends on getting a fair fill on both legs, and thin markets make that unreliable.
- If the simulated win rate comes back materially lower than what the chosen strikes were supposed to imply (e.g., strikes were picked for an ~85% probability of staying out of the money but the simulation shows well under that), treat it as a red flag and skip - it means the live IV/expected-move estimate and the strike selection are inconsistent with each other.
- Log the full simulation output to `strategy/trade_log.jsonl` alongside the trade decision, including skips.

## Exit rules

- **Profit target:** close at a majority of max profit (the test-lab artifact mostly used ~75-95% of max credit collected).
- **Stop loss:** close if the loss reaches roughly the premium collected (not the full width of the spread), to avoid letting a defined-risk trade ride to its max loss unnecessarily.
- **Time exit:** close by a fixed time before market close (the test-lab artifact used 3:20pm ET) rather than holding into the final minutes.

## Logging

Every decision — both legs' fill status, strikes, premium collected, and the probability/IV data behind the strike selection — appended to `strategy/trade_log.jsonl`, tagged `"strategy": "intraday_credit_spread"`.
