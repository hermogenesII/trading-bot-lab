# XAUTrendH1 — rejected

**Reviewer verdict:** rejected on sizing on 2026-12-10. Do not run a CostProbe, write a cBot, or re-register this family with a tighter stop. This file records the decision; it is not an active registration.

The proposed H1 rule used a 2 × ATR(14) stop. The measured minimum is 1 lot with a 100 oz contract, and one unit of price movement is approximately €91.8 per lot. The measured H1 ATR(14) median is $6.66, so the median stop is $13.31 and risks approximately €1,222 at minimum volume.

At the largest declared balance, €25,000, the 1% risk cap is €250 and the maximum stop for one minimum lot is about $2.72. The registered stop does not fit; every signal would be skipped. A cost probe cannot change this sizing result. The configuration fails the 100-trade floor before entry, so commission and financing should not be measured for it.

The €10,000 rung is excluded. Do not tighten the stop to make gold fit; the reviewer found that such a stop would be inside the measured spread. No strategy backtest or 2025 test is authorized for this family.
