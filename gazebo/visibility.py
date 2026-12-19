#!/usr/bin/env python3
"""Compatibility entry point: persist guides for the next generated world."""
import subprocess,sys
from pathlib import Path
if __name__=='__main__':
    raise SystemExit(subprocess.call([sys.executable,str(Path(__file__).resolve().parents[1]/'appearance.py'),*sys.argv[1:]]))
