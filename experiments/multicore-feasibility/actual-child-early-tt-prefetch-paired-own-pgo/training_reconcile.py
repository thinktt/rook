"""Unchanged paired own-PGO body in this experiment namespace."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/training_reconcile.py'
exec(compile(source.read_text(),str(source),'exec'))
