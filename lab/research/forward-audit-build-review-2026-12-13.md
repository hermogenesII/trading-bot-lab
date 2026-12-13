# Forward-audit build review — ETHVolTrendH4, 2026-12-13

Purpose: confirm that the code intended for the 4–8 week demo execution audit is the same
strategy that produced the frozen results, and that the only differences are audit
scaffolding and safety guardrails.

Compared: `lab/bots/ETHVolTrendH4/repro/2025-ethusd-h4-eur1000-holdout/source.cs`
(the code that ran the holdout, 263 lines) against
`lab/bots/ETHVolTrendH4/src/ETHVolTrendH4.cs` (the current source, 544 lines).

## 1. Trading logic is unchanged

`diff -u` reports **exactly two removed lines** in the entire file:

```
-            if (!IsBacktesting)
-                Print("ETHVolTrendH4 is backtest-only; no position was opened.");
```

Every other difference is an addition. There is no other deletion, so no strategy
statement was rewritten.

Constants, identical in both files:

```
Label                 = "ETHVolTrendH4"
ExpectedSymbol        = "ETHUSD"
RiskFraction          = 0.005
MinimumEligibleUnits  = 0.02
AtrPeriod             = 14
VolatilityLookback    = 100
BreakoutLookback      = 20
ExitLookback          = 10
```

The three new constants (`ApprovedDemoAccountNumber = 5983868`,
`RegisteredSpreadAssumptionPips = 8.0`, `ExpectedSymbolLeverage = 3.0`) are used only in
guardrails and audit records — none of them enters sizing, stops, entries or exits.

The minimum-volume branch is byte-identical apart from an added audit record before the
existing `return`:

```csharp
if (volume + 1e-9 < MinimumEligibleUnits)
{
    _skippedBelowMinimum++;
    Print(...);
    if (_isForwardAudit) { RecordForwardAudit(...); }
    return;
}
```

`OnPositionClosed` is logging only: it serialises the closed position and removes its
dictionary entry. It does not place, amend or close anything.

## 2. The safety property is preserved and made stricter

The frozen source refused to run outside a backtest at all. The current source replaces
that with an **account allowlist**, which is the property that actually matters:

```csharp
private bool IsApprovedDemoAccount()
{
    return !Account.IsLive &&
           Account.Number == ApprovedDemoAccountNumber &&
           string.Equals(Account.Asset.Name, "EUR", StringComparison.OrdinalIgnoreCase);
}
```

Checked twice: at start, and again before the first entry each bar. A live account can
never pass. The symbol/timeframe guard is untouched, so the bot still refuses anything
other than ETHUSD H4 — which means attaching it to the existing ETHUSD **H1** chart
produces a refusal, not a silently different strategy.

## 3. Mirror alignment

`lab/tools/align.py --check` → `ETHVolTrendH4 ok 7c8a0952686e (2 frozen run(s) built from
an older source)`.

That note is correct and expected: the two frozen runs used the backtest-only source,
which is preserved inside their `repro/` folders. The repo `src/` matches what cTrader
builds.

## 3a. Pre-start state check, 2026-12-13 14:54 UTC

Reviewed before the start, from the running app (`get_balance`, `list_charts`,
`get_positions`) and a screen capture.

| Item | State |
|---|---|
| Account widget | `Spotware · Demo · 5983868 · €1,000.00 · 1:100` |
| `connectionState` | `Authenticated` |
| Balance / equity / free margin | €1,000.00 / €1,000.00 / €1,000.00 |
| Margin used | €0.00 |
| Positions / pending orders | 0 / 0 |
| Currency / type | EUR / Hedged |
| `ETHVolTrendH4` instance | exists: `Demo · 5983868 · Spotware · EURUSD · h1` |
| All open charts | EURUSD h1, XAUUSD h1 ×2, US 500 h1, US TECH 100 h1, GERMANY 40 h1, ETHUSD h1 |
| Market state | `Inactive (Starts in 4:06:32)` — Sunday, venue closed |

**The instance is configured on EURUSD H1, not ETHUSD H4.** The bot's own guard refuses
that pair/timeframe and stops without opening a position, so an accidental start today
fails safe — but it produces an empty audit. The symbol and timeframe dropdowns on the
instance card must be set to ETHUSD / h4 before the audit exists.

No ETHUSD H4 chart is open; every chart in the workspace is H1.

**Volume-floor discrepancy.** `get_symbol_details("ETHUSD")` reports
`minVolume = 0.01`, `volumeStep = 0.01`, `maxVolume = 50`, `lotSize = 1` — and
`lab/research/universe.md` already records the venue minimum as 0.01 ETH. The bot
hardcodes `MinimumEligibleUnits = 0.02`, so the 0.02 figure used in the holdout
discussion is the **bot's self-imposed floor, not the venue's minimum**. The constant is
conservative (it can only skip a signal, never oversize one) and both frozen runs used
it, so nothing in the results changes. But the phrase "0.02 ETH minimum" in the
holdout review and README should read "the bot's 0.02 ETH floor (venue minimum 0.01)".
The €500 conclusion stands for a different reason: at €500, half-sizing into a 0.01
venue floor would under-risk by up to 50% per trade rather than censor the signal.

## 4. Verdict

**Approved to run the demo execution audit.** The audited logic is provably the frozen
logic; the delta is a guardrail swap plus write-only logging. No backtest re-run is
required or authorised — 2025 is consumed and the constants are identical.

One non-blocking gap: `OnStop` still returns early when `!IsBacktesting`
(`src:366`), so the audit will not write a final "stopped" record. Add that to the
follow-up list, not to this build.

Demo only. The allowlist makes that structural, not procedural.
