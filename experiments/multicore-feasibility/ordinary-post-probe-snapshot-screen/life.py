"""Unchanged replay and 250ms idle bodies, rebound to this screen's H8 namespace."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-screen/life.py'
exec(compile(source.read_text(),str(source),'exec'))
