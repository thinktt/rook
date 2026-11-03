"""Original finite controller, rebound only to lazy-low source/test/lowering scope."""
import common as c
text=(c.REUSE/"pipeline.py").read_text().replace("demanded-influence-cache-admission-","lazy-low-partition-admission-").replace("demanded Influence cache admission","lazy-low partition admission")
exec(compile(text,str(c.REUSE/"pipeline.py"),"exec"))
