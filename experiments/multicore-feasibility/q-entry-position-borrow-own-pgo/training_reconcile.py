#!/usr/bin/env python3
"""Independent324-life raw audit and exactly one actual profdata remerge."""
import sys
sys.dont_write_bytecode=True
from recipe import load

if __name__=='__main__':
    load('training_reconcile.py')['main']()
