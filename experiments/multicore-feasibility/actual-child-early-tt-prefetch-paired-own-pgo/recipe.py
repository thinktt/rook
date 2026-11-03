"""Reuse fixed216 profile recipe and same-order real remerge; no third merge."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/recipe.py'
text=source.read_text().replace('paired-influence-own-pgo','actual-child-early-tt-prefetch-paired-own-pgo').replace('One unchanged paired-ray source76 instrumented image;','One unchanged early actual-child TT source76 instrumented image;')
exec(compile(text,str(source),'exec'))
