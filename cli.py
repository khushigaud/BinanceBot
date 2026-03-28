#!/usr/bin/env python3
"""
Top-level entry point.
Run this script directly:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
"""

import sys
import os

# Ensure the project root is on the path when running as a script
sys.path.insert(0, os.path.dirname(__file__))

from bot.cli import main

if __name__ == "__main__":
    main()
