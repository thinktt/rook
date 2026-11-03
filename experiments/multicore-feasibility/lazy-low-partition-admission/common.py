"""Thin lazy-low numeric/generic admission; source preparation imports start no jobs."""
from pathlib import Path
REUSE=Path(__file__).resolve().parent.parent/"demanded-influence-cache-admission"
exec(compile((REUSE/"common.py").read_text(),str(REUSE/"common.py"),"exec"))
SOURCE=FEAS/"lazy-low-partition";SOURCE_ROOT=RAW/"workspaces/lazy-low-partition-20261103-01"
READY=SOURCE/"source-ready.json";READY_SHA="f32bdbf4457b677e658f22ba9e23f1af77b58fd3b92a6feea07cfd9cb1139c9e"
REVIEW=SOURCE/"source-plan.md";PARENT_REVIEW=SOURCE/"parent-source-review.md";SOURCE_IDENTITY="source-ready:"+READY_SHA
SAVED_LOWERING=OLD_RAW/"lowering/candidate"
EXCLUSIVE_PREFLIGHT=RAW/'lazy-low-partition-admission-preflight-20261103-01.json';EXCLUSIVE_PREFLIGHT_SHA='2dd6220c056ddfddce9fb3e615783b6756ea3189cb5563bb1a53a8d8af56c59b'
PREFLIGHT_SCRIPT=ROOT/"tools/exclusive_guest_preflight.py"
LEGACY_TESTS=["priority_permutation_matches_definition_for_ternary_and_long_sequences","pinned_captures_remain_and_quiet_discovered_checks_are_excluded","promotions_are_queen_only_quiet_before_captures_without_quiet_king_or_double_push","black_ep_and_pawn_check_prefixes_use_higher_file_first","capture_preferences_use_strict_thresholds_original_attacker_and_wrapping","preferred_reverse_and_low_partition_preserve_exact_shared_evasion_order","slider_direct_check_uses_projected_source_and_capture_set_is_pseudo_legal"]
def source():
    assert sha(READY)==READY_SHA;r=read(READY);m=r["sourceMaps"];assert sha(m["path"])==m["sha256"];maps=read(m["path"])
    assert Path(r["sourceRoot"])==SOURCE_ROOT and maps["candidateRoot"]==r["sourceRoot"] and maps["baselineRoot"]==r["baselineRoot"]
    assert len(maps["baseline"])==76 and len(maps["candidate"])==77
    assert BUILD.source_snapshot(SOURCE_ROOT)==maps["candidate"] and BUILD.source_snapshot(Path(r["baselineRoot"]))==maps["baseline"]
    assert sha(r["baselineSourceReady"]["path"])==r["baselineSourceReady"]["sha256"]=="58f8d9ceb62d4f7c6973868df582f8d31b2806ef8e24e535454b4c6d0c5765f6"
    assert read(r["baselineSourceReady"]["path"])["sourceAfter"]==maps["baseline"]
    assert {n for n in maps["baseline"] if maps["baseline"][n]!=maps["candidate"][n]}=={"src/tactical.rs"}
    assert set(maps["candidate"])-set(maps["baseline"])=={"src/tactical/lazy_low_partition_tests.rs"} and not set(maps["baseline"])-set(maps["candidate"])
    for key in ["sourcePlan","sourcePatch"]:assert sha(r[key]["path"])==r[key]["sha256"]
    a=(SOURCE_ROOT/"src/tactical.rs").read_text();b=(Path(r["baselineRoot"])/"src/tactical.rs").read_text()
    assert a[a.index("mod tests {"):]==b[b.index("mod tests {"):]
    return dict(r,sourceBefore=maps["baseline"],sourceAfter=maps["candidate"])
def declarations(text):return re.findall(r"#\[test\]\s*fn\s+(\w+)\s*\(",text)
def groups():
    r=source();new=r["newTestDeclarations"];assert len(new)==7 and r["panicControlCfg"]=="panic = unwind"
    assert declarations((SOURCE_ROOT/"src/tactical/lazy_low_partition_tests.rs").read_text())==new
    text=(SOURCE_ROOT/"src/tactical.rs").read_text();assert declarations(text[text.index("mod tests {"):])==LEGACY_TESTS
    return [dict(name=name,selector=prefix,features=[],ignored=[],expectedTests=[prefix+n for n in names]) for name,prefix,names in [("lazy-low-new","tactical::lazy_low_partition_tests::",new),("tactical-direct","tactical::tests::",LEGACY_TESTS)]]
def caps():return dict(CAPS,**{g["name"]:90 for g in groups()})
_base_environment=environment

def environment(tests=False):
    env=_base_environment(tests)
    if tests:env["RUSTFLAGS"]="-C target-cpu=x86-64 -C panic=unwind"
    return env
_base_tests=tests

def tests(raw,g):
    result=_base_tests(raw,g);stderr=Path(raw)/(g["name"]+".stderr");commands=re.findall(r"Running `([^`]+)`",stderr.read_text());assert commands
    executable=Path(shlex.split(commands[-1])[0]);assert executable.is_relative_to(Path(raw)/"test-target") and executable.is_file()
    compile_commands=[shlex.split(x) for x in commands if "--crate-name rook2 " in x and "--test" in shlex.split(x)];assert len(compile_commands)<=1
    for cmd in compile_commands:assert "panic=unwind" in cmd and "panic=abort" not in cmd
    return dict(result,executable=bind(executable),stdout=bind(Path(raw)/(g["name"]+".stdout")),stderr=bind(stderr),panic="unwind")
def reused_numeric():return dict(newExecutions=0,scope="Retained image/build admission only; no additional reused numeric group is claimed.")
_base_code_paths=code_paths

def code_paths():return sorted(set(_base_code_paths()+list(REUSE.glob("*.py"))+[REUSE/"plan.md",PREFLIGHT_SCRIPT]))
def prospective(require_final=False):
    r=source();old=retained();namespace=housekeeping_namespace();selected=groups();preflight=None
    paths=code_paths()+[READY,REVIEW,PARENT_REVIEW,Path(r["sourceMaps"]["path"]),OLD_IMAGE,PAIRED_RESULTS,PAIRED_CLOSURE,Path(old["receipt"]["path"]),Path(old["terminalAudit"]["path"]),OLD_RAW/"candidate-build/build.stderr"]
    paths += [SOURCE_ROOT/n for n in r["sourceAfter"]]+[Path(r["baselineRoot"])/n for n in r["sourceBefore"]]+[Path(r[k]["path"]) for k in ["baselineSourceReady","sourcePatch","sourcePlan"]]
    paths += [SAVED_LOWERING/n for n in ["disassembly.txt","symbols.txt","sections.txt"]]+[OLD_RAW/"lowering/result.json"]+list(map(Path,BUILD.cargo_configs(SOURCE_ROOT)))
    if EXCLUSIVE_PREFLIGHT is not None and EXCLUSIVE_PREFLIGHT_SHA is not None:
        assert sha(EXCLUSIVE_PREFLIGHT)==EXCLUSIVE_PREFLIGHT_SHA;v=read(EXCLUSIVE_PREFLIGHT)
        assert v["complete"] and v["failure"] is None and v["selfAffinity"]==v["housekeepingCpus"]==H and v["reservedCpus"]==[2,4,6,14]
        assert not v["busyUserThreadsObservedOnReservedCpus"] and all(v["priorPidsAbsent"].values()) and v["sampleEndedMonotonicNs"]-v["sampleStartedMonotonicNs"]>=10**9
        assert v["sourceScript"]==bind(PREFLIGHT_SCRIPT) and v["placementCommon"]==bind(measure.HERE/"common.py");preflight=bind(EXCLUSIVE_PREFLIGHT);paths.append(Path(EXCLUSIVE_PREFLIGHT))
    if require_final:assert preflight is not None,"fresh parent exclusive preflight must be bound before RUN"
    return dict(schema="rook2-lazy-low-partition-admission-preparation-v1",sourceReady=bind(READY),sourceIdentity=SOURCE_IDENTITY,sourceProof=bind(REVIEW),parentSourceReview=bind(PARENT_REVIEW),source=r["sourceAfter"],baseline=r["sourceBefore"],retained=old,
        limits=LIMITS,stageCaps=caps(),helperCpus=H,actualHousekeepingNamespace=namespace,groups=selected,expectedExecutions=14,sourceFileCount=77,testsOnlyStackBytes=16777216,testPanic="unwind",testsTotalAllocatedSeconds=180,
        newGenericBuilds=1,newRetainedBuilds=0,newEngineLives=0,newBenchmarks=0,newPgo=0,compilerReviewRequired=True,exclusivePreflight=preflight,pendingFinalInputs=[] if preflight else ["exclusivePreflight"],codegenIdentityFields=sorted(IDENTITY_FIELDS),inputSha256={str(p):sha(p) for p in sorted(set(paths))})
def preparation(path):
    p=read(path);assert p==prospective(require_final=True);return p
_base_retained=retained

def retained():
    result=_base_retained();saved=read(OLD_RAW/"lowering/result.json");assert saved["complete"] and saved["images"]["candidate"]==bind(OLD_IMAGE)
    for name in ["disassembly.txt","symbols.txt","sections.txt"]:assert sha(SAVED_LOWERING/name)==saved["rawSha256"]["candidate"][name]
    return dict(result,savedLowering=bind(OLD_RAW/"lowering/result.json"))
