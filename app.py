#!/usr/bin/env python3
"""Entry point: ``python app.py``."""

import sys

from calc.ui import CalcApplication


def main() -> int:
    return CalcApplication().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
