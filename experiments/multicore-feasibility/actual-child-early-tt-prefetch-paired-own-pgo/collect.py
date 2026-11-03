"""Nine-config adapter of the unchanged native collection/supervision body."""
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'paired-influence-own-pgo/collect.py'
text=source.read_text().replace('paired-influence-own-pgo','actual-child-early-tt-prefetch-paired-own-pgo')
CHANGES=[('[0]*10', '[0]*9'), ('index%10', 'index%9'), ('all(sorted(counts)==[5]*6+[6]*4 for counts in slots.values())', 'all(counts==[6]*9 for counts in slots.values())'), ('54 cases/ten configs: four slots6 and six slots5 per config; not perfectly balanced', '54 cases/nine configs: every slot6 per config; balanced'), ('[SERIAL_BUILD,PREVIOUS_BUILD,CURRENT_BUILD]', '[SERIAL_BUILD,CURRENT_BUILD]'), ('ten250ms', 'nine250ms'), ('==540', '==486'), ('==10', '==9'), ("state['terminalNativeReceipts']=550", "state['terminalNativeReceipts']=495"), ('Exactly540 original replay lives: ten configs, one observation plus10 idle lives.', 'Exactly486 original replay lives: nine configs, one observation plus9 idle lives.'), ('complete540 fixed original54 replay lives;10 idle', 'complete486 fixed original54 replay lives;9 idle')]
for old,new in CHANGES:
    assert old in text,old
    text=text.replace(old,new)
exec(compile(text,str(source),'exec'))
