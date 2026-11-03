#!/usr/bin/env python3
"""Fixed original54×8 generic/BMI1 joint-profile trainer; preserved recipe, no tuning."""
import sys
sys.dont_write_bytecode=True
from recipe import load

if __name__=='__main__':
    load('train.py')['main']()
