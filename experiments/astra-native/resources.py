#!/usr/bin/env python3
"""Group recorded whole-process resource use by image and table size.

Run after replay/verify.mjs. This reads the original wait4 and wire receipts.
All observations, including excluded warmups, count toward high-water marks.
"""
import collections
import hashlib
import json
import re
import statistics
import sys
from pathlib import Path


def receipt(path, digest):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest, path
    return json.loads(data)


def describe(run):
    m = json.loads((run / "manifest.json").read_text())
    summary = json.loads((run / "summary.json").read_text())
    rows = list(map(json.loads, (run / "runs.jsonl").read_text().splitlines()))
    assert summary["complete"] and len(rows) == len(m["schedule"]) == summary["runs"]
    images = {entry["key"]: entry["sha256"] for entry in m["engines"]}
    samples = collections.defaultdict(list)
    for index, (step, row) in enumerate(zip(m["schedule"], rows, strict=True)):
        assert index == row["i"] and all(row[k] == v for k, v in step.items())
        name = f'{index:04d}-{row["id"]}-{row["key"]}'
        native = receipt(run / f"{name}.native.json", row["receipt_sha256"])
        wire = receipt(run / f"{name}.wire.json", row["wire_sha256"])
        sizes = re.findall(r"^cm_parm tts=(\d+)$", wire["stdout"], re.MULTILINE)
        assert len(sizes) == 1 and wire["status"] == "pass"
        image = images[row["key"]]
        assert native["engine_sha256_before"] == native["engine_sha256_after"] == image
        assert native["native_post_exec"]["affinity"] == [m["cpu"]]
        assert native["native_post_exec"]["tasks"] == [str(native["native_pid"])]
        assert native["native_exit_code"] == 0 and native["failure"] is None
        samples[row["key"], int(sizes[0])].append(native)

    groups = []
    for (image, size), group in sorted(samples.items()):
        peaks = [r["maxrss_linux_kib"] for r in group]
        totals = {field: sum(r[field] for r in group) for field in (
            "major_faults", "minor_faults", "voluntary_context_switches",
            "involuntary_context_switches",
        )}
        groups.append(dict(image=image, tts_bytes=size, launches=len(group),
                           maxrss_kib=max(peaks), median_maxrss_kib=statistics.median(peaks),
                           **totals))
    return dict(images=images, groups=groups, runs=len(rows), cpu=m["cpu"],
                scope="Linux wait4 for the full child, including warmups and a short pre-exec prefix. "
                      "RSS includes shared pages. Fault counts do not establish no swap. "
                      "Task and affinity checks are post-exec point observations.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Python assertions are required")
    if len(sys.argv) != 2:
        raise SystemExit("Supply one completed standard profile replay directory")
    print(json.dumps(describe(Path(sys.argv[1])), indent=2))
