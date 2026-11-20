#!/usr/bin/env python3
"""Run seo-ranker straight from a checkout, with nothing installed:

    python run.py audit https://example.com
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seoranker.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
