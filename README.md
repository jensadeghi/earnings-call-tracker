# Earnings call tracker

Line up a company's stock price, minute by minute, with its earnings call transcript, to find which remarks moved the price.

## Goal

For an earnings call, collect:

1. The intraday price and volume for the call window, including pre-market and after-hours trading.
2. The call transcript, with a timestamp for each speaker turn.

Then match the two to show which parts of the call came just before a sharp rise or fall in the price.

## First company: Oscar Health (OSCR)

- OSCR reports before the market opens and holds its call at 8:00 AM ET (for example, Q3 2026 on November 5, 2026).
- The call ends before the 9:30 AM open, so only pre-market trading overlaps with it. Pre-market volume is thin, so the price moves are noisier than during regular hours.

## Price data

The source is Yahoo Finance's chart endpoint, with pre- and post-market data turned on:

```
https://query1.finance.yahoo.com/v8/finance/chart/OSCR?interval=2m&period1=<unix start>&period2=<unix end>&includePrePost=true
```

Limits to know:

- 1-minute bars go back about 30 days, 2- and 5-minute bars about 60 days, and hourly bars about 730 days.
- Pre-market volume comes back as 0.

## Status

Planning. Code and data will be added here as the work goes on.
