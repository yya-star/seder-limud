"""The add-on's remembered state – moved to core/state.py in 2.0.36 (shared by the parts). This name stays, so the home
part and older callers keep working; it is the same module's functions, the same file."""

from ..core.state import NAME, get, put  # noqa: F401

__all__ = ["NAME", "get", "put"]
