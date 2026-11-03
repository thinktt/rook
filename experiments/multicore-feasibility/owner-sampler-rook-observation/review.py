#!/usr/bin/python3
"""Existing map parser, one post-collection symbol batch, then saved-only validation."""
import argparse,collections,json,re,time
from pathlib import Path
import observe as c

def sampler(directory,row):
    mode=row['variant'];native=c.read(directory/'native.json');v=c.read(directory/'sampler-env.json');pid=native['native_pid']
    expected={'LD_PRELOAD':str(c.LIBRARY),'OWNER_SAMPLER_MODE':'armed','OWNER_SAMPLER_OUTPUT':str(directory/'sampler.jsonl'),'OWNER_SAMPLER_INTERVAL_US':'10000'}
    assert v['selected']==(expected if mode=='armed' else dict.fromkeys(expected)) and v['mappedLibrary']==(mode=='armed')
    if mode=='unloaded':assert not (directory/'sampler.jsonl').exists();return dict(mode=mode,samples=0)
    data=c.PC.rows(directory/'sampler.jsonl',16*1024**2);s,f=c.PC.one(data,'startup'),c.PC.one(data,'final')
    assert set(r['type'] for r in data)=={'startup','final','sample','map'}
    assert s['signal']==c.read(c.SMOKE)['startup']['signal'] and s['version']==1 and s['mode']=='armed' and s['interval_ns']==s['timer_interval_ns']==f['timer_interval_ns']==10000000
    assert all(s[k]==pid for k in ['pid','owner_tid','creator_tid','clock_owner_tid','recipient_tid']) and f['terminal_tid']==pid and f['structural_ok']
    for record in [s,f]:
        for key,value in record.items():
            if key.endswith('_errno') or key in ['error_bits','prior_handler_conflict','prior_mask_blocked','handler_replaced']:assert value==0,(key,value)
    assert all(f[k]==0 for k in ['overflow','unexpected','wrong_tid','clock_failures','negative_overrun','pending_before','pending_after','final_mask_blocked'])
    samples=[r for r in data if r['type']=='sample'];n=len(samples);assert n>=10 and s['capacity']==65536
    assert f['delivered']==f['recorded']==f['dumped']==n and [r['seq'] for r in samples]==list(range(n))
    assert all(r['tid']==pid and r['overrun']>=0 and native['start_monotonic_ns']<=r['mono_ns']<native['reaped_monotonic_ns'] for r in samples)
    assert [r['mono_ns'] for r in samples]==sorted(r['mono_ns'] for r in samples)
    missing=sum(r['overrun'] for r in samples);assert missing==f['overruns'] and missing/n<=.01 and f['clean']==(missing==0)
    low=f['disarm_cpu_before_ns']-s['arm_cpu_after_ns'];high=f['disarm_cpu_after_ns']-s['arm_cpu_before_ns'];assert 0<=low<=high
    margin=max(3,int(high/10000000*.01));assert low/10000000-margin<=n+missing<=high/10000000+margin
    maps=[r for r in data if r['type']=='map' and r['stage']=='final'];assert maps and any(r['type']=='map' and r['stage']=='startup' for r in data)
    for sample in samples:
        assert any(int(r['line'].split()[0].split('-')[0],16)<=sample['pc']<int(r['line'].split()[0].split('-')[1],16) for r in maps),'unmapped delivered PC'
    return dict(mode=mode,samples=n,missingOverruns=missing,lossFraction=missing/n,ownerCpuBoundsNs=[low,high],expirationMargin=margin,sampler=c.bind(directory/'sampler.jsonl'))

def locations(raw,elf):
    result=[]
    for label in c.SCHEDULE:
        if label['variant']!='armed':continue
        d=raw/c.dirname(label);data=c.PC.rows(d/'sampler.jsonl',16*1024**2);s=c.PC.one(data,'startup');maps=[r for r in data if r['type']=='map' and r['stage']=='final']
        for sample in [r for r in data if r['type']=='sample']:
            location=c.PC.code_location(sample['pc'],maps,c.IMAGE,elf);assert location['module']!='[unmapped]'
            if 'elf_vaddr' in location:assert location['load_bias']==s['main_load_bias']
            result.append(dict(case=label['case'],pc=sample['pc'],**location))
    return result

def mapped(raw,deadline):
    a=raw/'readelf';a.mkdir();c.joined(a,['/usr/bin/readelf','-lW',str(c.IMAGE)],deadline,15)
    elf=c.PC.elf_description('',(a/'review.stdout').read_text(),control=False);pc=locations(raw,elf)
    addresses=sorted({r['elf_vaddr'] for r in pc if 'elf_vaddr' in r});assert len(addresses)<=4096,'bounded batch capacity; stop, never truncate'
    a=raw/'addr2line';a.mkdir();command=['/usr/bin/addr2line','-a','-f','-C','-e',str(c.IMAGE),*[hex(v) for v in addresses]]
    c.joined(a,command,deadline,60);lines=(a/'review.stdout').read_text().splitlines();assert len(lines)==3*len(addresses)
    names={}
    for i,address in enumerate(addresses):assert int(lines[3*i],16)==address;names[str(address)]=dict(function=lines[3*i+1],source=lines[3*i+2])
    c.write(raw/'symbols.json',dict(elf=elf,addresses=addresses,names=names,readelf=c.bind(raw/'readelf/review.stdout'),addr2line=c.bind(a/'review.stdout')))

def saved(raw):
    state=c.read(raw/'result.json');prep=c.read(state['preparation']['path']);c.verify(prep);assert c.bind(state['preparation']['path'])==state['preparation']
    assert state['failure'] is None and state['collectionComplete'] and state['firstPairPassed'] and len(state['runs'])==6
    symbols=c.read(raw/'symbols.json');elf=c.PC.elf_description('',(raw/'readelf/review.stdout').read_text(),control=False);assert symbols['elf']==elf
    assert not (raw/'readelf/review.stderr').read_bytes() and not (raw/'addr2line/review.stderr').read_bytes()
    lines=(raw/'addr2line/review.stdout').read_text().splitlines();assert len(lines)==3*len(symbols['addresses'])
    for i,address in enumerate(symbols['addresses']):assert int(lines[3*i],16)==address and symbols['names'][str(address)]==dict(function=lines[3*i+1],source=lines[3*i+2])
    previous=state['start'];posts=0;metrics=[]
    for label,item in zip(c.SCHEDULE,state['runs']):
        d=raw/c.dirname(label);row=c.read(d/'row.json');assert item['row']==c.bind(d/'row.json') and item['quality']==sampler(d,row)
        native,count=c.audit.lifetime(d,row,{k:label[k] for k in ['case','variant','warmup','repeat']},c.IMAGE,4,c.OPTIONS,prep['inputSha256']);posts+=count
        previous=c.UTIL.owned(d,row,previous,state['collectionDeadline']+60*10**9,state['owner']['pid']);metrics.append(dict(case=label['case'],variant=label['variant'],**{k:row[k] for k in c.base.METRICS}))
    assert posts==70 and previous<state['start']+300*10**9
    c.UTIL.housekeeping(raw,6);pc=locations(raw,elf);assert symbols['addresses']==sorted({r['elf_vaddr'] for r in pc if 'elf_vaddr' in r});counts=collections.Counter({'recognized-owner-wait/spin':0,'unknown-main':0,'main':0,'library/other-mapped':0});attribution=collections.Counter()
    for r in pc:
        name=symbols['names'].get(str(r.get('elf_vaddr')),{});function=name.get('function','??')
        wait=any(token in function for token in ['wait_completion','std::thread::park','std::sys::sync::condvar','std::sys::pal::unix::futex'])
        category='recognized-owner-wait/spin' if wait else 'unknown-main' if 'elf_vaddr' in r and function=='??' else 'main' if 'elf_vaddr' in r else 'library/other-mapped'
        counts[category]+=1;attribution[(r['case'],category,r['module'],function,name.get('source','unknown'))]+=1
    assert sum(counts.values())==len(pc)
    owner=c.read(raw/'map/review-owner.json');assert owner['complete'] and owner['wait']['exit']==owner['wait']['waitStatus']==0
    for tool in ['map','readelf','addr2line']:
        own=c.read(raw/tool/'review-owner.json');w=own['wait'];i=own['identity']
        assert own['complete'] and w['exit']==w['waitStatus']==0 and w['pid']==i['pid'] and w['startTicks']==i['startTicks'] and w['pgid']==i['pgid']==w['pid']
        assert w['parent']==i['parent']==(state['owner']['pid'] if tool=='map' else owner['identity']['pid']) and not Path('/proc/'+str(w['pid'])).exists()
    c.write(raw/'validation.json',dict(complete=True,posts=posts,nativeLives=6,wholeArmedOwnerSamples=len(pc),categories=dict(counts),symbolSourceCounts=[dict(case=k[0],category=k[1],module=k[2],function=k[3],source=k[4],samples=v) for k,v in sorted(attribution.items())],recognizedWaitBinsPartial=True,mainIsNotProvenExposed=True,allUnknownAndLibrarySamplesRetained=True,metrics=metrics,wholeArmedLifetimeIncludesStartupShutdown=True,helperSamples=0,criticalPathClaim=False,speedClaim=False,raw={str(p):c.sha(p) for p in raw.rglob('*') if p.is_file() and p.name not in ['result.json','validation.json']}))

def main():
    start=time.monotonic_ns();p=argparse.ArgumentParser();p.add_argument('raw',type=Path);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--map',action='store_true');g.add_argument('--saved',action='store_true');a=p.parse_args();state=c.read(a.raw/'result.json');assert time.monotonic_ns()<state['deadline']
    if a.map:mapped(a.raw,state['deadline']-8*10**9)
    else:saved(a.raw)
    assert time.monotonic_ns()<state['deadline'] and (a.map or time.monotonic_ns()<start+60*10**9)
if __name__=='__main__':main()
