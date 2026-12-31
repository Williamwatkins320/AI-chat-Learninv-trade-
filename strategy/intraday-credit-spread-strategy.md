# Intraday SPY Credit Spread / Iron Condor Strategy

Status: **ACTIVE, primary strategy as of 2026-12-27, capital available as of 2026-12-29.** The account owner stopped `dual-momentum-strategy.md` and went options-only (this strategy plus `long-options-strategy.md`). Designed 2026-12-27 at the account owner's request to approximate the "SPY bot test lab" artifact (a synthetic simulation built separately, not connected to real trading). Robinhood's `robinhood-trading` MCP server does not support multi-leg orders, so each spread is placed as two sequential single-leg orders, under a strict safety rule described below.

**Capital status:** the ETF positions were sold and the account owner confirmed cash settled 2026-12-29. Still verify the actual current settled-cash figure via `get_portfolio` before each trade rather than assuming exactly $500.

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

- **Total risk budget:** $500, **shared with `long-options-strategy.md` and `intraday-momentum-options-strategy.md`** — one position at a time across *all three* strategies combined, not one each. Check all three before opening any.
- **No naked short options ever**, enforced structurally by the leg-ordering rule above, not just by intention.
- **Underlying:** SPY only (most liquid US options market).
- **Structure:** put credit spread, call credit spread, or iron condor (both), each built from the leg-ordering rule above.
- **Collateral:** the short leg isn't naked-margined — it's covered by the long leg already held. The cash required is the strike width minus premium collected (Ă— 100 per contract), which must fit within whatever remains of the $500 budget after the long leg's cost — confirm via `get_portfolio`/buying power (and settled cash — see "Account settlement and PDT risk," below) before selling the short leg. At $500 total, this realistically allows one contract at a time.
- **Day-trade limit:** at most 3 same-day open-and-close round trips in any rolling 5-trading-day window, **across all three strategies combined**, checked live before every entry — see "Account settlement and PDT risk," below. This is a hard gate here, not just a guideline, because PDT actually applies to this account.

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

## Account settlement and PDT risk (corrected 2026-12-31: this account is `limited_margin`, not a plain cash account as earlier assumed)

An earlier version of this file assumed a plain cash account and concluded PDT didn't apply. A live `get_accounts` check on 2026-12-31 showed the account's actual type is `limited_margin` — **Pattern Day Trader rules DO apply.** 4+ same-day open-and-close round trips in a rolling 5 business days triggers a PDT restriction once account equity is below $25,000, which this $500 account always will be. With three strategies now capable of same-day round trips (this one, and `intraday-momentum-options-strategy.md`), hitting that count by accident is a real risk, not a theoretical one.

**This makes the day-trade limit above a hard, live-checked gate, not a guideline:** before opening any new position, pull actual recent account activity (`get_account_activity` or equivalent) and count real same-day round trips across `intraday_credit_spread`, `long_options`, and `intraday_momentum_options` combined over the trailing 5 trading days. If that count is already at 3, skip the entry and log why — do not open a 4th.

Settled cash still matters separately and should still be checked before every new entry (using unsettled proceeds risks a good-faith violation regardless of account type), but the PDT count above is now an equally binding constraint, not a secondary one.

## Collateral and preflight check

Before any live run (not just before each trade), verify what isn't visible from the strategy files alone:
1. **Buying power and settled cash** — the account needs roughly $500 available, shared across `long-options-strategy.md`, `intraday-momentum-options-strategy.md`, and this strategy combined (one $500 budget total, not $500 each), and (per "Account settlement and PDT risk," above) that amount needs to actually be settled, not just showing as buying power. Check `get_portfolio` before trading; if it's materially below what's needed, stop and log clearly rather than attempting a trade that may partially fill or trigger a GFV.
2. **Options approval level** — confirmed by the account owner (2026-12-27) as approved for the structures this strategy needs. If a short-leg sell order is ever rejected for an approval-level reason anyway, do not retry it or attempt a workaround — stop, log the rejection clearly, and leave the long leg (if already filled) exactly as described in the leg-ordering rule above.

## Strike selection

Pick strikes so the short leg sits outside a reasonable probability-of-touch band (the test-lab artifact used ~80%+ probability of staying out of the money as its bar) rather than guessing — pull implied volatility / options chain data via `robinhood-trading`'s quote tools to estimate the expected move, and set strikes outside that range.

## Expiration and cadence

Same-day (0DTE) or within the week, checked repeatedly through the trading day rather than once a month.

**Exits are scanned every 5 minutes during market hours** (see the runbook's `run_credit_spread_scan.bat`) — tighter than the 15-minute cadence used for `long-options-strategy.md`, since same-day/weekly positions decay and move faster. **Entries are also automated** (`run_credit_spread_entry.bat`, every 15 minutes, 9:25am-1:00pm ET) — updated 2026-12-31; this file's earlier "still manual" note is stale.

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
