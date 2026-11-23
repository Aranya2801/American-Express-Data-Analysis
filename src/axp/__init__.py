"""Small helper package for the American Express revenue study."""

from .data import load_annual, load_quarterly, load_segments, load_peers, load_actuals_2026

__all__ = ["load_annual", "load_quarterly", "load_segments", "load_peers", "load_actuals_2026"]
