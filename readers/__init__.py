"""
Módulo de lectores (readers).
"""

from .base_engine import BaseEngine
from .local_engine import LocalEngine
from .google_engine import GoogleEngine
from .engine_factory import EngineFactory

__all__ = [
    "BaseEngine",
    "LocalEngine",
    "GoogleEngine",
    "EngineFactory"
]