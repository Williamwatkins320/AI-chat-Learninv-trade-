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

- **Total risk budget:** $500, **shared with `long-options-strategy.md`** — one position at a time across *both* strategies combined, not one of each. Check both before opening either.
- **No naked short options ever**, enforced structurally by the leg-ordering rule above, not just by intention.
- **Underlying:** SPY only (most liquid US options market).
- **Structure:** put credit spread, call credit spread, or iron condor (both), each built from the leg-ordering rule above.
- **Collateral:** the short leg's margin requirement (strike width minus premium collected, Ă— 100 per contract) must fit within whatever remains of the $500 budget after the long leg's cost — confirm via `get_portfolio`/buying power before selling the short leg. At $500 total, this realistically allows one contract at a time.
- **Day-trade limit:** at most 3 same-day open-and-close round trips in any rolling 5-trading-day window (see "Pattern Day Trader risk," below). If opening a new position today would make the 4th same-day round trip in the trailing 5 trading days, skip the entry and log why — regardless of account type, since this is a self-imposed cap, not a reaction to a confirmed restriction.

## Position matching — identifying which broker positions belong together

`get_portfolio` returns individual option positions; it has no concept of "this put and that call are one iron condor." Since every spread here is placed as 2-4 separate single-leg orders, the scan and close logic must reconstruct the grouping itself, or it risks closing one leg of a spread while leaving the others open — recreating the exact naked exposure the leg-ordering rule exists to prevent.

**The match is done through `trade_log.jsonl`, not guessed from current positions alone:** every entry for this strategy must log all of that trade's legs together, under one `trade_id`, with their exact contract symbols (underlying, strike, expiration, type). Before closing anything, the scan must:
1. Read the most recent open `intraday_credit_spread` entry (or entries) in `trade_log.jsonl` for its `trade_id` and full list of leg contract symbols.
2. Look up each of those exact contract symbols in `get_portfolio` to confirm which ones are still open.
3. Only treat legs found together under the same `trade_id` as one spread for exit-rule and close-order purposes. Never infer a grouping from strike/expiration proximity alone — use the logged `trade_id`.

If a logged leg no longer appears in `get_portfolio` at all (not closed by this bot, no corresponding log entry) — see "Reconciliation," below, rather than assuming it's fine.

## Assignment risk — the one risk that isn't capped by this strategy's design

SPY options are American-style and physically settled. A short leg that goes deep in-the-money can be assigned at any time before expiration, not only at expiration — including specifically around ex-dividend dates, when deep in-the-money short calls are materially more likely to be exercised early to capture the dividend. Assignment means being forced into 100 shares of SPY per contract (tens of thousands of dollars of notional), which this $500 account cannot cover. This is not something the leg-ordering rule fixes — that rule caps loss on the *spread's own economics*, not on an assignment event that swaps an option for a stock position outright.

Mitigations built into the scan (reduce the exposure window, not eliminate the structural possibility):
- Treat any short leg whose delta has moved past roughly 0.90 (deep in-the-money) as a priority close trigger, checked on every scan pass, regardless of whether the normal profit-take/stop-loss/time-exit conditions have been hit yet.
- Before opening a new position, check whether SPY has an ex-dividend date before the chosen expiration, and if so prefer strikes/expirations that avoid holding a deep ITM short call through it, or skip the trade that cycle.
- If a position is ever found assigned (a stock position appears in `get_portfolio` that doesn't match anything in `trade_log.jsonl`), treat this as a halt condition: do not attempt to automatically resolve it (e.g., by selling the stock), log it clearly with full detail, and leave it for the account owner to handle manually given the amounts involved are well outside this strategy's budget.

## Pattern Day Trader risk

This strategy opens and closes positions same-day by design. On a margin account under $25,000 equity (this one, at $500), 4+ day trades within a rolling 5 business days triggers Pattern Day Trader restrictions, which can lock the account out of day trading for 90 days. On a cash account, PDT itself doesn't apply, but reusing unsettled funds too quickly triggers a good-faith violation instead. The day-trade limit in the guardrails above (max 3 in any rolling 5 trading days) is a self-imposed cap designed to stay under the PDT threshold regardless of which account type this is — confirm the actual account type and current settled cash separately; this cap reduces but does not replace that verification.

## Collateral and approval-level preflight check

Before any live run (not just before each trade), verify two things that aren't visible from the strategy files alone:
1. **Buying power** — the account needs roughly $500 available across `long-options-strategy.md` and this strategy combined. Check `get_portfolio` for current buying power before trading; if it's materially below $500, stop and log clearly rather than attempting a trade that may partially fill.
2. **Options approval level** — selling spreads/condors (even as separate single-leg orders) typically requires a higher approval tier than buying options alone. If a short-leg sell order is rejected for an approval-level reason, do not retry it or attempt a workaround — stop, log the rejection clearly, and leave the long leg (if already filled) exactly as described in the leg-ordering rule above.

## Strike selection

Pick strikes so the short leg sits outside a reasonable probability-of-touch band (the test-lab artifact used ~80%+ probability of staying out of the money as its bar) rather than guessing — pull implied volatility / options chain data via `robinhood-trading`'s quote tools to estimate the expected move, and set strikes outside that range.

## Expiration and cadence

Same-day (0DTE) or within the week, checked repeatedly through the trading day rather than once a month.

**Exits are scanned every 5 minutes during market hours** (see the runbook's `run_credit_spread_scan.bat`) — tighter than the 15-minute cadence used for `long-options-strategy.md`, since same-day/weekly positions decay and move faster. **Opening new positions is still manual** — it needs real-time strike/IV judgment at entry, not just a rule check.

## Reconciliation — when the log and the broker disagree

Every scan starts by comparing what `trade_log.jsonl` believes is open against what `get_portfolio` actually shows (see "Position matching," above). If they disagree — a logged leg is missing from the account with no corresponding close logged (most likely cause: assignment, or a missed scan while the OAuth token was expired) — do not guess or auto-correct. Log the discrepancy in full detail and treat it as a halt condition for this strategy until the account owner reviews it manually.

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
