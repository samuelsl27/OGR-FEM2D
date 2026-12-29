# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López
"""
The sparse LU of the reference: SciPy's SuperLU, with the memory it was
refused told apart from a matrix it cannot factorise (038-11, v0.0.188).

A zero pivot is a RuntimeError ("Factor is exactly singular"), one of the
failures that cut an increment (spec 007, T2). Memory refused is not: it
says nothing of the matrix, and taken for one a trial of the strength
reduction would count as one that does not converge, with a factor lower
than it should be. SciPy raises MemoryError, with no words, when the
factors do not fit; and RuntimeError, with SuperLU's own words, when one of
its working arrays does not ("SUPERLU_MALLOC fails for ..."). Both leave
here as a MemoryError that says it.

Author: Samuel Sáez López
"""
from __future__ import annotations

import re

from scipy.sparse.linalg import splu

#: SuperLU's words for an array it was refused (the names of its functions
#: and of its file memory.c)
_REFUSED = re.compile("malloc|calloc|memory", re.IGNORECASE)


def factorised(matrix):
    """``splu(matrix)`` (CSC): RuntimeError when the matrix is singular,
    MemoryError when there is no memory for its factors."""
    try:
        return splu(matrix)
    except MemoryError:
        pass
    except RuntimeError as err:
        if not _REFUSED.search(str(err)):
            raise
    raise MemoryError("not enough memory to factorise a system of "
                      f"{matrix.shape[0]} unknowns")
