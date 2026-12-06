"""Hace que `scripts` y `rpa` sean importables desde los tests."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
