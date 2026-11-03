"""Reuse H8/no-Git matched ordinary generic build, with no image execution."""
import common as c
exec(compile((c.REUSE/'build_adapter.py').read_text(),str(c.REUSE/'build_adapter.py'),'exec'))
