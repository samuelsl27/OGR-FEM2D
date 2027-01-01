# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The figures of the legend's marks (spec 040, D28): as many as the range asks
for, and no more.

With the marks v_k = lo + k D, D = (hi - lo) / n, the decimals are the least
d >= 0 that move no mark by more than D / 100 when it is rounded to d of
them: |round(v_k, d) - v_k| <= D / 100 for every k. Rounding to d decimals
moves a number by 10^-d / 2 at most, so d = ceil(log10(50 / D)) is always
enough, and the search ends there. Two marks that follow one another are D
apart, so after the rounding they are still 0.98 D apart or more: no two are
written alike. A round step takes fewer (0, 0.25, 0.5...: two).

Where the greatest mark is 1e5 or more, or under 1e-3, they are written in
scientific notation, with the same rule on each and at least two decimals
(three figures).

Author: Samuel Sáez López
"""
from __future__ import annotations

import math

from ogr_ui.numbers import format_number

#: the ends of what is written without an exponent
SMALL, LARGE = 1e-3, 1e5
#: a double has no more figures than these
MOST = 15


def figures(lo: float, hi: float, n: int) -> tuple[int, bool]:
    """(the decimals, whether in scientific notation) of the marks of a
    legend from ``lo`` to ``hi`` in ``n`` intervals."""
    n = max(1, int(n))
    step = abs(hi - lo) / n
    marks = [lo + k * (hi - lo) / n for k in range(n + 1)]
    top = max(abs(v) for v in marks)
    if not math.isfinite(top) or top == 0.0 or step == 0.0:
        return 2, False
    scientific = not SMALL <= top < LARGE
    for d in range(2 if scientific else 0, MOST):
        if all(abs(float(format_number(v, d, scientific=scientific)) - v) <= step / 100.0
               for v in marks):
            return d, scientific
    return MOST, scientific


def without_minus_zero(text: str) -> str:
    """-0.00 as 0.00: a mark that rounds to nought has no sign."""
    return text[1:] if text.startswith("-") and not text.strip("-0.e+") else text
