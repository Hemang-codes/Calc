#!/usr/bin/env python3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui import CalcApp

if __name__ == "__main__":
    sys.exit(CalcApp().run(sys.argv))
