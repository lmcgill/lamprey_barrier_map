"""Shared setup: every script runs from the project root, whatever folder it is started in."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
for d in ("data/raw", "data/topology", "data/layers", "data/work", "data/processed", "outputs"):
    os.makedirs(d, exist_ok=True)
