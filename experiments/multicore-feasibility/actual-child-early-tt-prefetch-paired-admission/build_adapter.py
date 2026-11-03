"""Reuse exact H8/no-Git matched ordinary generic build, no image execution."""
import common as c
exec(compile((c.REUSE/'build_adapter.py').read_text(),str(c.REUSE/'build_adapter.py'),'exec'))
