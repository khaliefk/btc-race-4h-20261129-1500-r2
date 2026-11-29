"""Scalp bot for the cbBTC 1-minute race: buy only decisive breakouts in
a volatile, rising market, then ride them with a wide trailing stop.
Python 3.13, standard library only.

Why this shape: the dev window is mostly flat chop (median 1-minute move
0 bps) with a few strong up-moves. Buying every dip or breakout in chop
loses to the ~15 bps round-trip cost (fees, slippage, pool impact), so
the bot waits for two confirmations before it spends anything: the market
has to be volatile (average 1-minute move over the last 20 bars at least
3 bps) and the close has to clear the 15-bar high by a full 10 bps, while
the fast EMA sits above the slow one. That combination fires only on real
breakouts. Exits use a 25 bps trailing stop and a 40 bps take-profit, so a
winner runs and a loser is cut, and the whole cash balance rides each
trade because the edge only survives when the move is big.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# Strategy knobs, all in basis points unless noted.
FAST_LEN = 8          # fast EMA length
SLOW_LEN = 13         # slow EMA length
SWING_N = 15          # bars back for the prior swing high
MARGIN_BPS = 10       # close must clear the prior high by this much
VOL_N = 20            # bars for the volatility filter
VOL_MIN_BPS = 3       # average 1-bar move over VOL_N bars must reach this
TRAIL_BPS = 25        # sell when close falls this far below the peak since entry
TAKE_BPS = 40         # sell when close is this far above the entry price
STOP_BPS = 25         # sell when close is this far below the entry price
SLIP_BPS = 100        # max slippage allowed on any order (1%)
MIN_BARS = 30         # bars of history before the first trade


class BreakoutBot:
    """Keeps the price history, the two EMAs and the open-trade state."""

    def __init__(self):
        self.closes = []
        self.fast = None
        self.slow = None
        self.in_pos = False
        self.entry_px = 0
        self.peak_px = 0

    def _ema_step(self, ema, n, price):
        # Integer EMA: alpha = 2 / (n + 1), so ema = (2*price + (n-1)*ema) / (n+1).
        return (2 * price + (n - 1) * ema) // (n + 1)

    def on_close(self, close):
        self.closes.append(close)
        if self.fast is None:
            self.fast = close
            self.slow = close
        else:
            self.fast = self._ema_step(self.fast, FAST_LEN, close)
            self.slow = self._ema_step(self.slow, SLOW_LEN, close)

    def uptrend(self):
        return self.fast is not None and self.fast > self.slow

    def volatile_enough(self):
        # Average absolute 1-bar move over the last VOL_N bars, in bps.
        if len(self.closes) < VOL_N + 1:
            return False
        window = self.closes[-VOL_N - 1:]
        total = 0
        for i in range(len(window) - 1):
            total += abs(window[i + 1] - window[i]) * 10000 // window[i]
        return total // VOL_N >= VOL_MIN_BPS

    def strong_breakout(self, close):
        # The close clears the high of the previous SWING_N bars by a margin.
        if len(self.closes) <= SWING_N:
            return False
        prior_high = max(self.closes[-SWING_N - 1:-1])
        return close * 10000 >= prior_high * (10000 + MARGIN_BPS)


    def exit_now(self, close):
        """True when the open trade should be closed at this close."""
        if close > self.peak_px:
            self.peak_px = close
        trail_hit = close * 10000 <= self.peak_px * (10000 - TRAIL_BPS)
        take_hit = close * 10000 >= self.entry_px * (10000 + TAKE_BPS)
        stop_hit = close * 10000 <= self.entry_px * (10000 - STOP_BPS)
        return trail_hit or take_hit or stop_hit or not self.uptrend()


def on_batch(state, batch):
    bot = state.bot
    close = state.close(SYMBOL)
    if close is None or state.warming_up:
        return []
    bot.on_close(close)

    holding = state.positions.get(SYMBOL)
    has_pos = holding is not None and holding.qty > 0

    if has_pos and not bot.in_pos:
        # The buy filled on the previous bar: open the trade at this close.
        bot.in_pos = True
        bot.entry_px = close
        bot.peak_px = close
    if not has_pos:
        bot.in_pos = False

    if len(bot.closes) < MIN_BARS:
        return []

    if bot.in_pos:
        if bot.exit_now(close):
            bot.in_pos = False
            return [{
                "side": "sell",
                "symbol": SYMBOL,
                "qty": holding.qty,
                "max_slippage_bps": SLIP_BPS,
            }]
        return []

    # Flat: buy a decisive breakout, only when the market is volatile
    # enough for the move to outrun the round-trip cost, and the trend is up.
    if bot.uptrend() and bot.volatile_enough() and bot.strong_breakout(close):
        spend = state.cash
        if spend >= 100_000_000:
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": spend,
                "max_slippage_bps": SLIP_BPS,
            }]
    return []


def on_hello(state):
    state.bot = BreakoutBot()


makefun_bars.run(on_batch, on_hello=on_hello)
