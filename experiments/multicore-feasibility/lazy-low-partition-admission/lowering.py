"""One candidate nm/annotated objdump; retained saved view, no compiler pass gate."""
import common as c
text=(c.REUSE/"lowering.py").read_text().split("\ndef audit(raw):",1)[0]
text=text.replace("if any('Influence::build_coherent' in name or re.search(r'influence::coherent::build(?:\\.llvm\\.\\d+)?$',name) for name in names):matched.append('producer')","if False:matched.append('producer')")
text=text.replace("(coherent|influence|evaluator|demanded_influence|quiescence)","(tactical|ordinary|quiescence)")
exec(compile(text,str(c.REUSE/"lowering.py"),"exec"))
def spans(source_root):
    lines=(source_root/"src/tactical.rs").read_text().splitlines();result={}
    for role,needle in [("order-by-all-owners","pub fn order_by("),("gap-passes","pub fn priority_sequence("),("q-order-callback","pub fn order_with_scratch(")]:
        begin=next(i for i,x in enumerate(lines) if needle in x);depth=0;opened=False
        for end in range(begin,len(lines)):
            depth+=lines[end].count("{")-lines[end].count("}");opened|="{" in lines[end]
            if opened and depth==0:break
        result[role]=dict(filename="src/tactical.rs",first=begin+1,last=end+1)
    return result

def sections(image):
    import struct
    data=Path(image).read_bytes();assert data[:6]==b"\x7fELF\x02\x01";offset=struct.unpack_from("<Q",data,40)[0];size,count,strings=struct.unpack_from("<HHH",data,58)
    headers=[struct.unpack_from("<IIQQQQIIQQ",data,offset+i*size) for i in range(count)];h=headers[strings];names=data[h[4]:h[4]+h[5]]
    return {names[h[0]:].split(b"\0",1)[0].decode():h[5] for h in headers if h[0] and h[2]&2}

def view(raw,label):
    directory=Path(raw)/"lowering"/label;root=Path(c.source()["baselineRoot"]) if label=="retained" else c.SOURCE_ROOT
    return inspect((directory/"disassembly.txt").read_text(),(directory/"symbols.txt").read_text(),root)
def audit(raw):
    raw=Path(raw);r=c.read(raw/"lowering/result.json");assert r["complete"] and r["engineRuns"]==0 and r["inspectionStatus"]=="SAVED; PARENT COMPILER REVIEW REQUIRED"
    assert r["sourceAfter"]==c.source()["sourceAfter"]
    for label in ["retained","candidate"]:
        assert c.bind(r["images"][label]["path"])==r["images"][label]
        for name,digest in r["rawSha256"][label].items():assert c.sha(raw/"lowering"/label/name)==digest
        actual=view(raw,label);contexts=actual.pop("contexts");assert actual==r["inspection"][label] and sections(r["images"][label]["path"])==r["allocatedSectionBytes"][label]
        for i,body in enumerate(contexts.values()):assert (raw/"lowering"/label/f"context-{i:02d}.txt").read_text()==body
    assert r["commands"]["retained"]==[] and len(r["commands"]["candidate"])==2
    return r

def main():
    import shutil
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--raw",type=Path,required=True);raw=parser.parse_args().raw.resolve();receipt,options=c.admit_build(raw/"candidate-build");out=raw/"lowering";out.mkdir()
    r=dict(schema="rook2-lazy-low-partition-lowering-v1",complete=False,failure=None,engineRuns=0,sourceReady=c.bind(c.READY),sourceAfter=c.source()["sourceAfter"],images={"retained":c.bind(c.OLD_IMAGE),"candidate":c.bind(raw/"rook2-generic")},commands={"retained":[],"candidate":[]},rawSha256={},inspection={},allocatedSectionBytes={},inspectionStatus="SAVED; PARENT COMPILER REVIEW REQUIRED");c.write(out/"attempt.json",r)
    try:
        for label in ["retained","candidate"]:
            directory=out/label;directory.mkdir();binary=r["images"][label]["path"]
            for name,command in [("symbols.txt",["/usr/bin/nm","-S","-C","--defined-only",binary]),("disassembly.txt",["/usr/bin/objdump","-d","-C","-l",binary])]:
                path=directory/name
                if label=="retained":shutil.copy2(c.SAVED_LOWERING/name,path)
                else:
                    r["commands"][label].append(command)
                    with path.open("xb") as stdout,path.with_name(name+".stderr").open("xb") as stderr:subprocess.run(command,stdout=stdout,stderr=stderr,timeout=30,check=True)
                    assert path.with_name(name+".stderr").stat().st_size==0
                assert path.stat().st_size<=64*1024**2
            actual=view(raw,label);contexts=actual.pop("contexts")
            for i,body in enumerate(contexts.values()):(directory/f"context-{i:02d}.txt").write_text(body)
            r["inspection"][label]=actual;r["allocatedSectionBytes"][label]=sections(binary);r["rawSha256"][label]={p.name:c.sha(p) for p in directory.iterdir() if p.is_file()}
        assert c.sha(raw/"rook2-generic")==receipt["binary_output"]["sha256"];r["complete"]=True
    except BaseException as error:r["failure"]=repr(error);raise
    finally:c.write(out/"result.json",r)
    audit(raw);print("Lazy-low owner/callback/frame/copy/text evidence saved; compiler decision pending parent review",flush=True)
if __name__=="__main__":main()
