# Preflight — ETHVolTrendH4 holdout attempt 2 (2026-12-13)

Run by reviewer via the Local MCP Server (`127.0.0.1:9876/mcp/`) at **2026-12-13T04:58Z**,
immediately before authorizing `20261213T120000Z-ETHVolTrendH4-HOLDOUT2`.

The MCP endpoint was reported as refusing connections. It was not: the listener was up on
`cTrader.Mac` pid 24368 and answered JSON-RPC normally. A bare `GET /mcp/` returns
**HTTP 400 by design**; an MCP client must POST `initialize` and carry the returned
`Mcp-Session-Id`. A client that cached a session id from before the 2026-12-13 00:43
restart will see no tools until it re-initializes.

## 1. Account connection

```
get_balance      connectionState = "Authenticated"
                 brokerName = Spotware | accountType = Hedged | leverage = 100
                 balance = 1000.00 | equity = 1000.00
get_server_time  utcTime = 2026-12-13T04:58:12Z
```

`isOnline` in `get_accounts_list` still reads `false`; that flag lags. The authoritative
check is `connectionState` plus a live quote, and both pass.

## 2. ETHUSD spot

```
bid 1473.741 | ask 1474.264 | spread 5.23 (pip units = 0.523 price units)
```

## 3. ETHUSD H4 coverage for the holdout window

Monthly counts for 2025. Note the `to` bound is exclusive of the end date, so each month
stops on its second-to-last day.

| Month | Bars | First | Last |
|---|---:|---|---|
| 2025-01 | 177 | 01-01T02:00Z | 01-30T22:00Z |
| 2025-02 | 161 | 02-01T02:00Z | 02-27T22:00Z |
| 2025-03 | 180 | 03-01T02:00Z | 03-30T21:00Z |
| 2025-04 | 173 | 04-01T01:00Z | 04-29T21:00Z |
| 2025-05 | 176 | 05-01T01:00Z | 05-30T21:00Z |
| 2025-06 | 168 | 06-01T01:00Z | 06-29T21:00Z |
| 2025-07 | 177 | 07-01T01:00Z | 07-30T21:00Z |
| 2025-08 | 180 | 08-01T01:00Z | 08-30T21:00Z |
| 2025-09 | 174 | 09-01T01:00Z | 09-29T21:00Z |
| 2025-10 | 180 | 10-01T01:00Z | 10-30T21:00Z |
| 2025-11 | 172 | 11-01T01:00Z | 11-29T22:00Z |
| 2025-12 | 180 | 12-01T02:00Z | 12-30T22:00Z |

**Total 2,098 H4 bars**, no month missing, no truncated edge. A full 2025 window queried
end-to-end returns a last bar at 2025-12-31T22:00Z. Against a 24/7 H4 calendar
(365 × 6 = 2,190) that is 95.8% — ordinary crypto gap level, no block of missing days.

## 4. M1 availability (the backtest runs on `m1BarsFromServer`)

```
ETHUSD M1 2025-12-29..2025-12-31 -> 1,000 bars (limit cap) — present
ETHUSD M1 2025-06-02..2025-06-03 ->   991 bars — present
```

## Verdict

All three preflight conditions pass: account `Authenticated`, live ETHUSD quote, and H4
history covering both ends of 2025 with M1 underneath. The holdout may start on the
approved config. The 10-minute deadline and the `report.json` requirement are unchanged.

Demo only.
