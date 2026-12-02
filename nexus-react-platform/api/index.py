"""Vercel Python Serverless Function entrypoint for NEXUS-ReAct FastAPI backend."""

import os
import sys

# Ensure repository root is on sys.path so `backend.app.*` imports resolve cleanly
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.app.main import app  # noqa: E402, F401
