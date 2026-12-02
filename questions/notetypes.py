"""(2.0.54) Moved to core/notetypes.py – a tool shared by several parts. This old address is the same module."""

import sys

from ..core import notetypes as _moved

sys.modules[__name__] = _moved
