# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Samuel Sáez López — Universidad Politécnica de Cartagena
"""
The operations, by toolset; importing this registers them all.

Author: Samuel Sáez López (UPCT)
"""
from . import (analysis, dynamic, flow, history, laboratory, mesh, model, project,  # noqa: F401
               results, statistics, thermal, water)
