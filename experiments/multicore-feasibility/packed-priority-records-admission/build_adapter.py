"""Reuse exact H8/no-Git ordinary generic build recipe."""
import common as c
exec(compile((c.REUSE/"build_adapter.py").read_text(),str(c.REUSE/"build_adapter.py"),"exec"))
