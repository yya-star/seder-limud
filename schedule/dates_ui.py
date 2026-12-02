"""(2.0.54) Moved to core/dates_ui.py – a tool shared by several parts. This old address is the same module."""

import sys

from ..core import dates_ui as _moved

sys.modules[__name__] = _moved
