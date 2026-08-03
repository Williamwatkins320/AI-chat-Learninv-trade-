# Knowledge Base — Harvard Finance Curricula (Financial Advisors, Firm Management, Hedge Funds, Quant)

Compiled from Harvard's own published program pages (HBS, Harvard Extension School, Harvard Kennedy School Executive Education, Harvard PhD finance sequence). Purpose: ground the trading system's design in what these programs actually teach, not folklore. This is background knowledge, not a source of new trade signals — any change to actual trade logic still goes through the same approval process as the rest of the strategy.

## 1. Harvard Business School — MBA Finance Curriculum

- **Investment Management and Capital Markets (IMCM):** capital markets, asset classes, investing styles and instruments, portfolio construction from the asset-owner perspective. [Course catalog](https://www.hbs.edu/coursecatalog/1446.html)
- **Investment Strategies:** equity markets from an institutional portfolio manager's perspective; evaluates the efficacy of value investing, arbitrage, and other active strategies critically (not as guaranteed alpha). [Course catalog](https://www.hbs.edu/coursecatalog/1425.html)
- **Behavioral Finance & Financial Stability research group:** studies investor biases — overconfidence, anchoring, loss aversion — and how they distort decisions (e.g., the "Behavioral Finance at JP Morgan" case on designing funds around known biases rather than assuming rational investors). [Program page](https://www.hbs.edu/behavioral-finance-and-financial-stability/Pages/default.aspx)

**Relevance to this system:** IMCM/Investment Strategies teach evaluating active strategies skeptically, not assuming they work — consistent with why every rule in `credit-spread-strategy.md` is tied to a specific tested result rather than a claimed edge. The behavioral finance work is the academic backbone for *why* the system is mechanical and rules-based rather than discretionary: it removes the exact biases (overconfidence, loss aversion, lottery preference) that the Boyer & Vorkink and Barber-et-al-on-Robinhood papers already showed cost retail traders money.

## 2. Harvard Kennedy School Executive Education — Investment Decisions and Behavioral Finance

Two-day program (Faculty Chair Richard Zeckhauser) on decision-making under risk/uncertainty for people who manage assets and construct portfolios. Covers: behavioral insights into markets, crash beliefs from investor surveys, debt cycles, and — notably — "big data, smart beta, and other things investors fear," i.e. explicitly teaching skepticism toward the newest and shiniest strategies rather than chasing them. [Program page](https://www.hks.harvard.edu/educational-programs/executive-education/investment-decisions-and-behavioral-finance)

## 3. Harvard Extension School — Finance Graduate Program (ALM in Finance)

12-course program covering microeconomics, business valuation, investment theory, corporate finance, plus specialized quant electives. One elective explicitly covers **the four pillars of quantitative finance**: data management/analytics, quantitative investment strategies, portfolio management, and risk management — the same four buckets this system's spec, config, and trade log map onto. [Program page](https://extension.harvard.edu/academics/programs/finance-graduate-program/)

## 4. Harvard PhD Finance — Asset Pricing (John Y. Campbell, John H. Cochrane)

The deepest layer: Campbell's second-year PhD asset pricing course and textbook *Financial Decisions and Markets* (with Cochrane's *Asset Pricing* as the standard companion) cover multiperiod models with time-varying discount rates and consumption-based asset pricing — the theoretical foundation under why risk premia (including the volatility risk premium this system harvests) exist and persist rather than being arbitraged away instantly. [Campbell's course](https://scholar.harvard.edu/campbell/financial-decisions-and-markets-course-asset-pricing) · [Cochrane's syllabus](https://www.johnhcochrane.com/syllabus-and-reading-list)

## 5. Canonical textbooks these programs sit on top of

These aren't Harvard-exclusive but are the books Harvard's own finance courses are built from and are consistent with CFA curriculum:

- Bodie, Kane & Marcus — *Investments* (the standard MBA investments text; broad, CFA-aligned treatment of derivatives)
- Hull — *Options, Futures, and Other Derivatives* (standard derivatives-pricing reference, including Black-Scholes)
- Cochrane — *Asset Pricing*; Campbell — *Financial Decisions and Markets* (PhD-level theory of risk premia)

## 6. Hedge fund / quant role requirements (industry-side, for context on skill areas — not a Harvard source, treated as background only)

Quant roles prioritize programming (Python/R), statistics, and market intuition over finance coursework specifically; portfolio/risk management, data analysis, and algorithmic execution are the core practical skill areas. This matches the shape of the system already built: mechanical signal generation (trend filter), defined risk sizing, and an audit log — the practical skeleton of what a junior quant/analyst role would actually build.

---

## Net takeaway

Nothing here suggests changing the approved strategy. If anything, it reinforces the existing constraints: mechanical rules over discretion (behavioral finance), skepticism toward the newest/trendiest approach (Kennedy School program), and grounding in tested risk premia rather than assumed edge (PhD asset pricing sequence). Flag if any specific idea from this research should become a proposed rule change — that would go through the same approval step as everything else in the spec.
