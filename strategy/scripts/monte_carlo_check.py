#!/usr/bin/env python3
"""
Pre-trade Monte Carlo check for the options strategies in this repo.

Simulates N price paths for the underlying using geometric Brownian motion,
parameterized by LIVE inputs (spot price, implied volatility) fetched from
the robinhood-trading MCP server immediately before this runs - never
hardcoded or remembered values. At each step along a path, options are
re-priced with Black-Scholes using the remaining time to expiration (not
just intrinsic value - an earlier version of this script got that wrong:
it marked value as intrinsic-only, which made every simulated path look
like an instant ~100% loss on an at-the-money option, since intrinsic
value ignores the time value actually paid for). Applies each strategy's
own exit rules (profit target / stop loss / time exit) along the path and
reports win rate and P&L distribution.

This is a risk-neutral GBM simulation with constant implied volatility: a
standard simplifying assumption for estimating probability of profit, not
a claim that real markets are exactly lognormal or that IV stays constant
(real markets have volatility smiles, term structure, and jumps this
misses). Treat the output as a sanity check against the strategy's own
strike/rule choices, not a guarantee.

Usage examples:

Long option (long_options strategy):
  python3 monte_carlo_check.py long_call \\
      --spot 712.50 --iv 0.14 --dte 35 \\
      --strike 715 --premium 8.20 \\
      --stop-loss-pct 50 --profit-take-pct 100 --time-exit-dte 7

Credit spread or iron condor (intraday_credit_spread strategy, same-day/0DTE):
  --dte is a fraction of a 24-hour calendar day, NOT a whole trading day -
  for a same-day position, set it to (hours actually remaining to
  expiration) / 24, e.g. 6.2 hours left is --dte 0.2583, not --dte 1.
  Passing --dte 1 here would simulate a full 24 hours of price movement
  for a position that may only have a few hours left, wildly overstating
  risk (an earlier version of this example did exactly that, and this
  script now refuses that combination - see the --time-exit-hours check
  below).
  python3 monte_carlo_check.py iron_condor \\
      --spot 712.50 --iv 0.14 --dte 0.2583 --steps-per-day 48 \\
      --short-put 705 --long-put 700 --short-call 720 --long-call 725 \\
      --credit 1.20 --profit-take-pct 80 --time-exit-hours 5.83

Add --volume and --open-interest to get a liquidity flag in the output.
"""
import argparse
import json
import math
import random
import sys

TRADING_DAYS_PER_YEAR = 252


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_price(spot, strike, tau_years, rate, iv, kind):
    """Black-Scholes value. tau_years <= 0 falls back to intrinsic value."""
    if tau_years <= 1e-9 or iv <= 0:
        return max(spot - strike, 0.0) if kind == "call" else max(strike - spot, 0.0)
    sqrt_tau = math.sqrt(tau_years)
    d1 = (math.log(spot / strike) + (rate + 0.5 * iv * iv) * tau_years) / (iv * sqrt_tau)
    d2 = d1 - iv * sqrt_tau
    if kind == "call":
        return spot * norm_cdf(d1) - strike * math.exp(-rate * tau_years) * norm_cdf(d2)
    return strike * math.exp(-rate * tau_years) * norm_cdf(-d2) - spot * norm_cdf(-d1)


def simulate_path(spot, iv, steps, dt_years, rate):
    """One GBM price path under the risk-neutral measure (no directional edge assumed)."""
    price = spot
    path = [price]
    drift = (rate - 0.5 * iv * iv) * dt_years
    vol = iv * math.sqrt(dt_years)
    for _ in range(steps):
        price = price * math.exp(drift + vol * random.gauss(0, 1))
        path.append(price)
    return path


def pnl_long_option(path, kind, strike, premium, rate, iv, dt_years, total_steps,
                     stop_loss_pct, profit_take_pct, time_exit_step):
    for i, price in enumerate(path):
        tau = (total_steps - i) * dt_years
        value = bs_price(price, strike, tau, rate, iv, kind)
        pnl_pct = (value - premium) / premium * 100
        triggered = pnl_pct <= -stop_loss_pct or pnl_pct >= profit_take_pct
        at_time_exit = time_exit_step is not None and i >= time_exit_step
        if triggered or at_time_exit:
            return (value - premium) * 100
    final_value = bs_price(path[-1], strike, 0.0, rate, iv, kind)
    return (final_value - premium) * 100


def pnl_spread(path, structure, strikes, credit, rate, iv, dt_years, total_steps,
                profit_take_pct, stop_loss_credit_mult, time_exit_step):
    width = 0
    if structure == "put_credit_spread":
        width = strikes["short_put"] - strikes["long_put"]
    elif structure == "call_credit_spread":
        width = strikes["long_call"] - strikes["short_call"]
    elif structure == "iron_condor":
        width = max(
            strikes["short_put"] - strikes["long_put"],
            strikes["long_call"] - strikes["short_call"],
        )
    max_profit = credit * 100
    max_loss = (width - credit) * 100

    def pnl_at(price, tau):
        value_short = 0.0
        value_long = 0.0
        if structure in ("put_credit_spread", "iron_condor"):
            value_short += bs_price(price, strikes["short_put"], tau, rate, iv, "put")
            value_long += bs_price(price, strikes["long_put"], tau, rate, iv, "put")
        if structure in ("call_credit_spread", "iron_condor"):
            value_short += bs_price(price, strikes["short_call"], tau, rate, iv, "call")
            value_long += bs_price(price, strikes["long_call"], tau, rate, iv, "call")
        pnl = (credit + value_long - value_short) * 100
        return max(min(pnl, max_profit), -max_loss)

    for i, price in enumerate(path):
        tau = (total_steps - i) * dt_years
        pnl = pnl_at(price, tau)
        triggered = pnl <= -stop_loss_credit_mult * credit * 100 or pnl >= profit_take_pct / 100 * max_profit
        at_time_exit = time_exit_step is not None and i >= time_exit_step
        if triggered or at_time_exit:
            return pnl
    return pnl_at(path[-1], 0.0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("structure", choices=["long_call", "long_put", "put_credit_spread", "call_credit_spread", "iron_condor"])
    p.add_argument("--spot", type=float, required=True, help="Current underlying price (live quote)")
    p.add_argument("--iv", type=float, required=True, help="Implied volatility, annualized decimal e.g. 0.14 (live, from options chain)")
    p.add_argument("--dte", type=float, required=True, help="Days to expiration")
    p.add_argument("--rate", type=float, default=0.0, help="Risk-free rate, annualized decimal")
    p.add_argument("--sims", type=int, default=1000)
    p.add_argument("--steps-per-day", type=int, default=4)
    p.add_argument("--strike", type=float, help="long_call/long_put strike")
    p.add_argument("--premium", type=float, help="long_call/long_put premium paid per share")
    p.add_argument("--stop-loss-pct", type=float, default=50)
    p.add_argument("--profit-take-pct", type=float, default=100)
    p.add_argument("--time-exit-dte", type=float, help="long_options: exit when this many days to expiration remain")
    p.add_argument("--time-exit-hours", type=float, help="intraday: exit after this many hours from now")
    p.add_argument("--short-put", type=float)
    p.add_argument("--long-put", type=float)
    p.add_argument("--short-call", type=float)
    p.add_argument("--long-call", type=float)
    p.add_argument("--credit", type=float, help="net credit collected per share, for spreads/condor")
    p.add_argument("--stop-loss-credit-mult", type=float, default=1.0, help="stop when loss reaches this many multiples of credit collected")
    p.add_argument("--volume", type=int, help="contract volume, for a liquidity flag only")
    p.add_argument("--open-interest", type=int, help="open interest, for a liquidity flag only")
    args = p.parse_args()

    if args.time_exit_hours is not None and args.dte >= 1:
        sys.exit(
            f"--dte {args.dte} with --time-exit-hours {args.time_exit_hours} looks like the "
            "trading-day/calendar-hours unit mistake this script used to make silently: "
            "--time-exit-hours only makes sense for a same-day/intraday position, where --dte "
            "should be a fraction of a day (hours actually remaining to expiration / 24), not a "
            "whole number like 1. Recompute --dte as hours_to_expiration / 24 and retry."
        )

    dt_years = 1.0 / TRADING_DAYS_PER_YEAR / args.steps_per_day
    total_steps = max(1, int(round(args.dte * args.steps_per_day)))

    time_exit_step = None
    if args.structure in ("long_call", "long_put") and args.time_exit_dte is not None:
        remaining_steps = args.time_exit_dte * args.steps_per_day
        time_exit_step = max(0, total_steps - int(round(remaining_steps)))
    if args.structure not in ("long_call", "long_put") and args.time_exit_hours is not None:
        time_exit_step = max(0, int(round(args.time_exit_hours / 24.0 * args.steps_per_day)))

    pnls = []
    for _ in range(args.sims):
        path = simulate_path(args.spot, args.iv, total_steps, dt_years, args.rate)
        if args.structure in ("long_call", "long_put"):
            if args.strike is None or args.premium is None:
                sys.exit("long_call/long_put require --strike and --premium")
            kind = "call" if args.structure == "long_call" else "put"
            pnl = pnl_long_option(path, kind, args.strike, args.premium, args.rate, args.iv,
                                   dt_years, total_steps, args.stop_loss_pct, args.profit_take_pct,
                                   time_exit_step)
        else:
            strikes = {"short_put": args.short_put, "long_put": args.long_put,
                       "short_call": args.short_call, "long_call": args.long_call}
            if args.credit is None:
                sys.exit("spreads/condor require --credit")
            pnl = pnl_spread(path, args.structure, strikes, args.credit, args.rate, args.iv,
                              dt_years, total_steps, args.profit_take_pct, args.stop_loss_credit_mult,
                              time_exit_step)
        pnls.append(pnl)

    pnls.sort()
    n = len(pnls)
    wins = sum(1 for x in pnls if x > 0)

    result = {
        "structure": args.structure,
        "n_sims": n,
        "inputs": {"spot": args.spot, "iv": args.iv, "dte": args.dte, "rate": args.rate},
        "win_rate": round(wins / n, 4),
        "mean_pnl_usd": round(sum(pnls) / n, 2),
        "median_pnl_usd": round(pnls[n // 2], 2),
        "p5_pnl_usd": round(pnls[int(n * 0.05)], 2),
        "p95_pnl_usd": round(pnls[int(n * 0.95)], 2),
        "worst_pnl_usd": round(pnls[0], 2),
        "best_pnl_usd": round(pnls[-1], 2),
        "caveat": "Risk-neutral GBM, Black-Scholes repricing along the path, constant IV. Does not model volatility smile, term structure, or jumps. A sanity check, not a guarantee.",
    }
    if args.volume is not None or args.open_interest is not None:
        thin = (args.volume is not None and args.volume < 10) or (args.open_interest is not None and args.open_interest < 50)
        result["liquidity"] = {
            "volume": args.volume,
            "open_interest": args.open_interest,
            "flag": "THIN - wide spreads/bad fills likely, consider skipping" if thin else "ok",
        }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
