#!/usr/bin/env python3
"""
main.py — BitePlate SRMS entry point
Run:  python main.py
"""
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.dirname(__file__))

from ui.console import BitePlateApp


def main():
    app = BitePlateApp()
    app.run()


if __name__ == "__main__":
    main()
