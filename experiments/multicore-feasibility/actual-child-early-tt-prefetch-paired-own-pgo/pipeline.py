"""Same joined3000s pipeline, adapted only to declared nine-config counts/source."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/pipeline.py'
text=source.read_text().replace('paired-influence-own-pgo','actual-child-early-tt-prefetch-paired-own-pgo')
text=text.replace('540 comparison+10idle','486 comparison+9idle').replace('6 controls reused','13 controls reused').replace('216+540+10','216+486+9')
exec(compile(text,str(source),'exec'))
