"""HeatGuard CLI - offline heat-stress safety guidance.

Guidance only; not medical advice.
"""

from .core import Assessment, assess, heat_index_c, heat_index_f, risk_category

__version__ = "0.1.0"

__all__ = [
    "Assessment",
    "__version__",
    "assess",
    "heat_index_c",
    "heat_index_f",
    "risk_category",
]
