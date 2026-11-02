#!/usr/bin/env python3
"""Bounded synthetic sampler admission only; never launches an engine.

The parent freezes source hashes and separately authorizes execution. Example:
  python3 control_runner.py --output /absolute/fresh/directory \
      --sampler-sha256 <sha256> --control-sha256 <sha256> --runtime-sha256 <sha256>
No retries, installations, privilege changes, or host/global affinity changes.
"""

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import selectors
import signal
import subprocess
import time


HERE = Path(__file__).resolve().parent
H = {0, 1, 2, 3, 8, 9, 10, 11, 12, 13}
CPUS = {"owner": 14, "helper0": 6, "helper1": 4}
RATES_US = (1000, 1370)
PHASES = ("owner_a", "owner_sleep", "owner_b", "owner_blocked",
          "owner_unmasked", "owner_recursive", "owner_io_wait",
          "owner_pending_prepare", "owner_pending_io")
POLICY = {
    "whole_seconds": 180, "build_seconds": 120, "metadata_seconds": 10,
    "run_seconds": 20, "stdout_cap_bytes": 262144,
    "stderr_cap_bytes": 262144, "directory_cap_bytes": 8388608,
    "report_cap_bytes": 4194304, "minimum_busy_samples": 200,
    "minimum_correct_region_fraction": 0.5,
    "busy_delivery_ratio_range": [0.5, 1.5],
    "maximum_sleep_samples": 2, "maximum_sleep_owner_cpu_ns": 50000000,
    "minimum_sleep_helper_cpu_ns": 500000000,
    "minimum_io_helper_cpu_ns": 40000000,
    "maximum_nonblocked_overrun_fraction": 0.01,
    "maximum_descriptive_overhead_ratio": 1.25,
    "minimum_descriptive_work_rate_ratio": 0.80,
}


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def kill_group(pid, sig):
    try:
        os.killpg(pid, sig)
        return "sent"
    except ProcessLookupError:
        return "absent"


def run_command(command, directory, environment, cpus, seconds, deadline):
    """One owned process group; bounded stream prefixes survive every failure."""
    directory.mkdir()
    record = {"command": [str(x) for x in command], "requested_affinity": sorted(cpus),
              "timeout_seconds": seconds, "failure": None, "cleanup": []}
    started = time.monotonic()
    usage_before = resource.getrusage(resource.RUSAGE_CHILDREN)
    process = None
    selector = selectors.DefaultSelector()
    files = {}
    sizes = collections.Counter()
    exit_observation = None
    try:
        for name in ("stdout", "stderr"):
            files[name] = (directory / (name + ".txt")).open("xb")
        # This runner has no Python threads. Set the child's affinity before exec,
        # including before the preload constructor; control verifies all threads.
        process = subprocess.Popen(
            record["command"], cwd=HERE, env=environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
            preexec_fn=lambda: os.sched_setaffinity(0, cpus),
        )
        record["pid"] = process.pid
        for name, stream in (("stdout", process.stdout), ("stderr", process.stderr)):
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ, name)
        end = min(deadline, started + seconds)
        while selector.get_map() or exit_observation is None:
            if exit_observation is None:
                # Reserve the PID/PGID even after exit. Never call poll()/wait()
                # until all possible group signals have finished.
                exit_observation = os.waitid(
                    os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            require(time.monotonic() < end, "stage deadline exceeded")
            total_bytes = sum(p.stat().st_size for p in directory.iterdir() if p.is_file())
            require(total_bytes <= POLICY["directory_cap_bytes"], "stage output cap exceeded")
            for key, _ in selector.select(timeout=min(0.05, max(0, end - time.monotonic()))):
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
                    continue
                name = key.data
                cap = POLICY[name + "_cap_bytes"]
                remaining = max(0, cap - sizes[name])
                files[name].write(chunk[:remaining])
                files[name].flush()
                sizes[name] += len(chunk)
                require(sizes[name] <= cap, name + " cap exceeded")
        record["observed_exit"] = {"code": exit_observation.si_code,
                                   "status": exit_observation.si_status}
        require(exit_observation.si_code == os.CLD_EXITED and exit_observation.si_status == 0,
                "nonzero stage exit")
        record["returncode"] = process.wait(timeout=1)
    except BaseException as error:
        record["failure"] = repr(error)
    finally:
        if process is not None:
            if process.returncode is None:
                # This runner is the sole reaper. WNOWAIT kept the leader alive
                # or zombie, so its numeric PGID cannot have been recycled.
                record["cleanup"].append(kill_group(process.pid, signal.SIGKILL))
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    record["failure"] = record["failure"] or "leader not reaped after SIGKILL"
            # A successful child was reaped above; never signal its group here.
            record["returncode"] = process.returncode
        for key in list(selector.get_map().values()):
            key.fileobj.close()
        selector.close()
        for stream in files.values():
            stream.close()
        usage_after = resource.getrusage(resource.RUSAGE_CHILDREN)
        record.update(
            elapsed_seconds=time.monotonic() - started,
            joined_user_seconds=usage_after.ru_utime - usage_before.ru_utime,
            joined_system_seconds=usage_after.ru_stime - usage_before.ru_stime,
            stream_bytes=dict(sizes),
        )
        record["files"] = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)}
                           for p in directory.iterdir() if p.is_file()}
        if sum(v["bytes"] for v in record["files"].values()) > POLICY["directory_cap_bytes"]:
            record["failure"] = record["failure"] or "terminal stage output cap exceeded"
        write_json(directory / "receipt.json", record)
    return record


def rows(path, cap):
    require(path.is_file(), "missing JSONL output: " + str(path))
    require(path.stat().st_size <= cap, "JSONL output exceeds cap")
    result = []
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            require(len(line) <= 65536, "JSONL line exceeds cap")
            value = json.loads(line)
            require(isinstance(value, dict) and isinstance(value.get("type"), str), "bad JSONL row")
            result.append(value)
    return result


def one(data, kind):
    found = [r for r in data if r["type"] == kind]
    require(len(found) == 1, "expected one " + kind + " row")
    return found[0]


def elf_description(nm_text, elf_text, control=True):
    require("Elf file type is DYN" in elf_text, "control must be a PIE ET_DYN")
    symbols = {}
    for line in nm_text.splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[1] in ("t", "T"):
            symbols[parts[0]] = (int(parts[2], 16), int(parts[3], 16))
    if control:
        for name in ("owner_busy_a", "owner_busy_b", "helper_busy"):
            require(name in symbols and symbols[name][1] > 0, "missing sized control symbol " + name)
        require(symbols["owner_busy_a"] != symbols["owner_busy_b"], "owner code regions alias")
    loads = []
    for line in elf_text.splitlines():
        parts = line.split()
        if parts and parts[0] == "LOAD":
            loads.append({"offset": int(parts[1], 16), "vaddr": int(parts[2], 16),
                          "filesz": int(parts[4], 16), "memsz": int(parts[5], 16),
                          "flags": "".join(parts[6:-1])})
    require(loads, "no ELF PT_LOAD segments")
    return {"symbols": symbols, "loads": loads}


def admit_handler(nm_text, disassembly, dynamic):
    """Fail closed on an unrecognized handler, rather than infer safe lowering."""
    sized = [line.split() for line in nm_text.splitlines()
             if line.split() and line.split()[0] == "handler"]
    require(len(sized) == 1 and len(sized[0]) == 4 and sized[0][1] in ("t", "T"),
            "collector lacks one sized handler symbol")
    start, size = int(sized[0][2], 16), int(sized[0][3], 16)
    require(size > 0 and "<handler>:" in disassembly, "handler disassembly missing")
    require(re.search(r"\((?:FLAGS|FLAGS_1)\).*\b(?:BIND_NOW|NOW)\b", dynamic) is not None,
            "collector lacks BIND_NOW; lazy PLT resolution is inadmissible")
    instructions, calls = [], []
    pattern = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{2}\s+)+\s*(\S+)\s*(.*)$")
    for line in disassembly.splitlines():
        match = pattern.match(line)
        if not match:
            require(re.match(r"^\s*[0-9a-f]+:", line) is None, "unparsed handler instruction")
            continue
        address, mnemonic, operands = int(match[1], 16), match[2], match[3]
        require(start <= address < start + size, "disassembly escaped sized handler")
        require("(bad)" not in line, "invalid handler instruction")
        require(mnemonic in ("call", "callq", "lcall", "jmp", "jmpq", "ljmp") or
                re.search(r"\b(?:callq?|lcall|jmpq?|ljmp)\b", operands) is None,
                "unrecognized prefixed control transfer")
        instructions.append((address, mnemonic))
        if mnemonic in ("call", "callq", "lcall"):
            target = re.search(r"<([^>]+)>", operands)
            require(target is not None and "*" not in operands, "indirect/unresolved handler call")
            name = target[1]
            require(name in ("clock_gettime@plt", "__errno_location@plt", "clock_gettime", "__errno_location"),
                    "inadmissible handler call: " + name)
            calls.append(name)
        elif mnemonic.startswith("j") or mnemonic.startswith("loop") or mnemonic == "ljmp":
            target = re.fullmatch(r"\s*((?:0x)?[0-9a-f]+)\s+<([^>]+)>\s*", operands)
            require(target is not None and "*" not in operands,
                    "indirect/unresolved handler jump or loop")
            require(start <= int(target[1], 16) < start + size,
                    "handler jump or loop escaped sized symbol")
            require(target[2] == "handler" or target[2].startswith("handler+0x"),
                    "handler jump or loop targets another symbol")
    require(instructions and instructions[0][0] == start and any(m in ("ret", "retq") for _, m in instructions),
            "handler instruction/return shape not recognized")
    require(any(name.startswith("clock_gettime") for name in calls)
            and any(name.startswith("__errno_location") for name in calls),
            "expected resolved clock/errno calls absent; manual lowering review needed")
    require("__atomic" not in disassembly and "libatomic" not in disassembly
            and "_dl_runtime_resolve" not in disassembly, "atomic/lazy-resolver handler dependency")
    return {"symbol": "handler", "address": start, "size": size,
            "instruction_count": len(instructions), "calls": calls, "bind_now": True,
            "disassembly_sha256": hashlib.sha256(disassembly.encode()).hexdigest(),
            "limit": "Conservative call/code-shape check; source review and control behavior remain necessary."}


def code_location(pc, mappings, executable, elf):
    """Resolve through map file offset and PT_LOAD, never first executable map."""
    for row in mappings:
        parts = row["line"].split(None, 5)
        require(len(parts) >= 5, "bad maps line")
        lo, hi = (int(x, 16) for x in parts[0].split("-"))
        if not lo <= pc < hi:
            continue
        name = parts[5].strip() if len(parts) == 6 else "[anonymous]"
        if name != str(executable):
            return {"module": name, "symbol": None}
        require("x" in parts[1], "control PC in nonexecutable mapping")
        file_offset = int(parts[2], 16) + pc - lo
        for segment in elf["loads"]:
            if segment["offset"] <= file_offset < segment["offset"] + segment["filesz"]:
                require("E" in segment["flags"], "control PC in nonexecutable PT_LOAD")
                address = segment["vaddr"] + file_offset - segment["offset"]
                names = [name for name, (start, size) in elf["symbols"].items()
                         if start <= address < start + size]
                return {"module": name, "symbol": names[0] if len(names) == 1 else None,
                        "elf_vaddr": address, "load_bias": pc - address}
        raise RuntimeError("control PC outside file-backed PT_LOAD")
    return {"module": "[unmapped]", "symbol": None}


def validate_control(data, native_pid, mode):
    require(one(data, "complete").get("ok") is True, "synthetic control incomplete")
    thread_rows = [r for r in data if r["type"] == "thread"]
    require(len(thread_rows) == 3, "expected exactly three control threads")
    threads = {r["role"]: r for r in thread_rows}
    require(set(threads) == set(CPUS), "unexpected control roles")
    require(len({r["tid"] for r in thread_rows}) == 3, "duplicate control TID")
    for role, cpu in CPUS.items():
        r = threads[role]
        require(r["pid"] == native_pid and r["cpu"] == cpu and r["affinity_count"] == 1,
                "actual control placement differs for " + role)
    require(threads["owner"]["tid"] == native_pid, "owner is not native main TID")
    events = [r for r in data if r["type"] == "phase"]
    require([(r["phase"], r["event"]) for r in events] ==
            [(p, event) for p in PHASES for event in ("begin", "end")], "phase order differs")
    phases = {}
    previous_end = -1
    for begin, end in zip(events[::2], events[1::2]):
        require(previous_end <= begin["mono_ns"] < end["mono_ns"], "invalid phase clock order")
        require(begin["owner_cpu_ns"] <= end["owner_cpu_ns"], "owner CPU clock reversed")
        helpers = [end["helper_cpu_ns"][i] - begin["helper_cpu_ns"][i] for i in range(2)]
        require(all(x >= 0 for x in helpers), "helper CPU clock reversed")
        phases[begin["phase"]] = {
            "begin_ns": begin["mono_ns"], "end_ns": end["mono_ns"],
            "elapsed_ns": end["mono_ns"] - begin["mono_ns"],
            "owner_cpu_ns": end["owner_cpu_ns"] - begin["owner_cpu_ns"],
            "helper_cpu_ns": helpers,
            "owner_cpu_to_elapsed": (end["owner_cpu_ns"] - begin["owner_cpu_ns"]) /
                                    (end["mono_ns"] - begin["mono_ns"]),
            "helper_cpu_to_elapsed": [x / (end["mono_ns"] - begin["mono_ns"]) for x in helpers],
        }
        require(end["owner_work_units"] >= begin["owner_work_units"], "work units reversed")
        phases[begin["phase"]]["work_units"] = end["owner_work_units"] - begin["owner_work_units"]
        previous_end = end["mono_ns"]
    for p in ("owner_a", "owner_b"):
        require(phases[p]["owner_cpu_ns"] >= 950000000, "busy phase too short")
        require(phases[p]["work_units"] > 0, "busy phase has no work count")
    sleep = phases["owner_sleep"]
    require(sleep["elapsed_ns"] >= 950000000, "sleep phase too short")
    require(sleep["owner_cpu_ns"] <= POLICY["maximum_sleep_owner_cpu_ns"], "owner ran during sleep")
    require(all(x >= POLICY["minimum_sleep_helper_cpu_ns"] for x in sleep["helper_cpu_ns"]),
            "helper-only negative control lacks helper CPU")
    for name in ("owner_io_wait", "owner_pending_io"):
        p = phases[name]
        require(p["elapsed_ns"] >= 95000000 and p["owner_cpu_ns"] <= 50000000,
                "I/O negative control lacks an owner wait")
        require(all(x >= POLICY["minimum_io_helper_cpu_ns"] for x in p["helper_cpu_ns"]),
                "I/O negative control lacks helper CPU")
    require(one(data, "io")["poll_result"] == 0, "ordinary poll did not time out")
    pending = one(data, "pending_io")
    armed = mode == "armed"
    require(pending["expected_signal"] is armed and pending["pending_before"] == int(armed)
            and pending["poll_result"] == 0, "pending-I/O setup/result differs")
    require(pending["interruptions"] >= 1 if armed else pending["interruptions"] == 0,
            "pending timer signal did not exercise expected EINTR path")
    totals = [r for r in data if r["type"] == "total"]
    require(len(totals) == 3 and {r["role"] for r in totals} == set(CPUS), "missing CPU totals")
    for r in totals:
        require(r["tid"] == threads[r["role"]]["tid"] and r["cpu_ns"] > 0, "invalid thread CPU total")
    return {"threads": threads, "phases": phases, "totals": totals,
            "io": one(data, "io"), "pending_io": pending}


def validate_sampler(data, control, mode, interval_us, executable, elf):
    startup, final = one(data, "startup"), one(data, "final")
    owner = control["threads"]["owner"]["tid"]
    require(startup["version"] == 1 and startup["mode"] == mode, "sampler mode/version mismatch")
    require(all(startup[k] == owner for k in
                ("pid", "owner_tid", "creator_tid", "clock_owner_tid", "recipient_tid")),
            "measured-clock owner/creator/recipient mismatch")
    require(startup["interval_ns"] == interval_us * 1000, "sampler interval mismatch")
    requested_interval = interval_us * 1000 if mode == "armed" else 0
    require(startup["timer_interval_ns"] == final["timer_interval_ns"] == requested_interval,
            "queried timer interval differs")
    require(final["structural_ok"] is True and final["terminal_tid"] == owner, "sampler structural failure")
    for row in (startup, final):
        for key, value in row.items():
            if key.endswith("_errno") or key in ("error_bits", "prior_handler_conflict", "prior_mask_blocked"):
                require(value == 0, "sampler failure flag " + key)
    for key in ("overflow", "unexpected", "wrong_tid", "clock_failures", "negative_overrun", "handler_replaced"):
        require(final[key] == 0, "sampler loss/conflict: " + key)
    samples = [r for r in data if r["type"] == "sample"]
    require(final["delivered"] == final["recorded"] + final["overflow"]
            and final["recorded"] == final["dumped"] == len(samples), "sample count mismatch")
    require(len(samples) <= startup["capacity"], "sample buffer extent exceeded")
    require([r["seq"] for r in samples] == list(range(len(samples))), "sample sequence discontinuity")
    require(all(r["tid"] == owner and r["overrun"] >= 0 for r in samples), "invalid sample TID/overrun")
    require(all(a["mono_ns"] <= b["mono_ns"] for a, b in zip(samples, samples[1:])), "sample clocks reversed")
    require(final["overruns"] == sum(r["overrun"] for r in samples), "overrun accounting mismatch")
    if mode == "disarmed":
        require(not samples and final["overruns"] == 0 and final["clean"] is True, "disarmed collector sampled")
        return {"startup": startup, "final": final, "phases": {}}
    require(samples, "armed collector has no samples")
    require(0 < startup["arm_cpu_before_ns"] <= startup["arm_cpu_after_ns"]
            <= final["disarm_cpu_before_ns"] <= final["disarm_cpu_after_ns"], "invalid timer CPU endpoints")
    maps = [r for r in data if r["type"] == "map" and r["stage"] == "final"]
    require(maps, "no final address mappings")
    phases = {name: {"delivered": 0, "overruns": 0, "symbols": collections.Counter(),
                     "modules": collections.Counter()} for name in PHASES}
    outside = 0
    for sample in samples:
        location = code_location(sample["pc"], maps, executable, elf)
        require(location["module"] != "[unmapped]", "sample PC not in captured maps")
        if "load_bias" in location:
            require(location["load_bias"] == startup["main_load_bias"], "PIE bias disagrees with PT_LOAD mapping")
        require(location["symbol"] != "helper_busy", "owner sample attributed to helper region")
        found = [name for name, p in control["phases"].items()
                 if p["begin_ns"] <= sample["mono_ns"] < p["end_ns"]]
        if not found:
            outside += 1
            continue
        p = phases[found[0]]
        p["delivered"] += 1
        p["overruns"] += sample["overrun"]  # Missing observations, NEVER PC weight.
        p["symbols"][location["symbol"] or "[unresolved]"] += 1
        p["modules"][location["module"]] += 1
    for phase, symbol in (("owner_a", "owner_busy_a"), ("owner_b", "owner_busy_b")):
        p = phases[phase]
        require(p["delivered"] >= POLICY["minimum_busy_samples"], "insufficient busy samples in " + phase)
        require(p["symbols"][symbol] / p["delivered"] >= POLICY["minimum_correct_region_fraction"],
                "known-region attribution weak in " + phase)
        expected = control["phases"][phase]["owner_cpu_ns"] / (interval_us * 1000)
        p["cpu_expiration_estimate"] = expected
        p["delivery_ratio"] = p["delivered"] / expected
        lo, hi = POLICY["busy_delivery_ratio_range"]
        require(lo <= p["delivery_ratio"] <= hi, "gross CPU-clock delivery bias in " + phase)
    require(phases["owner_sleep"]["delivered"] <= POLICY["maximum_sleep_samples"],
            "samples follow helper CPU during owner sleep")
    require(phases["owner_blocked"]["delivered"] == 0
            and phases["owner_pending_prepare"]["delivered"] == 0,
            "signal masking did not suppress delivery")
    # Deferred notification may occur between the end/block and begin/unmask rows.
    blocked = control["phases"]["owner_blocked"]
    unmasked = control["phases"]["owner_unmasked"]
    masked_overruns = sum(r["overrun"] for r in samples
                          if blocked["begin_ns"] <= r["mono_ns"] < unmasked["begin_ns"])
    require(masked_overruns > 0, "blocked-signal control exposed no overrun")
    prepare, pending_io = control["phases"]["owner_pending_prepare"], control["phases"]["owner_pending_io"]
    pending_overruns = sum(r["overrun"] for r in samples
                          if prepare["begin_ns"] <= r["mono_ns"] < pending_io["end_ns"])
    require(pending_overruns > 0 and phases["owner_pending_io"]["delivered"] >= 1,
            "pending-I/O control lacks deferred delivery/overruns")
    other_overruns = final["overruns"] - masked_overruns - pending_overruns
    require(other_overruns / len(samples) <= POLICY["maximum_nonblocked_overrun_fraction"],
            "excess missing samples outside deliberate signal masking")
    require(phases["owner_recursive"]["delivered"] >= 10, "recursive control has insufficient samples")
    require(phases["owner_io_wait"]["delivered"] <= 2, "owner CPU samples during I/O wait")
    cpu_low = final["disarm_cpu_before_ns"] - startup["arm_cpu_after_ns"]
    cpu_high = final["disarm_cpu_after_ns"] - startup["arm_cpu_before_ns"]
    expirations = len(samples) + final["overruns"]
    margin = max(3, int(cpu_high / requested_interval * 0.01))
    require(cpu_low / requested_interval - margin <= expirations <= cpu_high / requested_interval + margin,
            "total timer expiration accounting has a gross unexplained gap")
    require(final["clean"] is False, "intentional overruns incorrectly reported clean")
    return {"startup": startup, "final": final, "phases": phases,
            "outside_phase_samples": outside, "masked_overruns": masked_overruns,
            "pending_io_overruns": pending_overruns, "other_overruns": other_overruns,
            "timer_cpu_ns_bounds": [cpu_low, cpu_high], "delivered_plus_missing_overruns": expirations,
            "expiration_accounting_margin": margin,
            "pc_weighting": "one per delivered sample; overruns are missing observations"}


def overhead_summary(runs):
    baseline = runs[0]
    result = []
    for run in runs[1:]:
        elapsed_ratio = run["process"]["elapsed_seconds"] / baseline["process"]["elapsed_seconds"]
        cpu = lambda r: r["process"]["joined_user_seconds"] + r["process"]["joined_system_seconds"]
        row = {"name": run["name"], "elapsed_ratio_to_unloaded": elapsed_ratio,
               "joined_cpu_ratio_to_unloaded": cpu(run) / cpu(baseline), "work_rate_ratios": {}}
        for phase in ("owner_a", "owner_b"):
            p, b = run["control"]["phases"][phase], baseline["control"]["phases"][phase]
            require(p["work_units"] > 0 and b["work_units"] > 0, "missing nonzero overhead work count")
            row["work_rate_ratios"][phase] = (p["work_units"] / p["owner_cpu_ns"]) / (b["work_units"] / b["owner_cpu_ns"])
        require(set(row["work_rate_ratios"]) == {"owner_a", "owner_b"}, "incomplete overhead phase comparison")
        row["gross_overhead_gate_passed"] = (
            elapsed_ratio <= POLICY["maximum_descriptive_overhead_ratio"] and
            all(x >= POLICY["minimum_descriptive_work_rate_ratio"] for x in row["work_rate_ratios"].values()))
        result.append(row)
    return {"observations": result,
            "interpretation": "One life per configuration: diagnostic ratios, no significance or exact sampler cost. Fixed CPU-duration work can conceal displaced useful work; consult reported work rates. Joined CPU includes both busy helpers."}


def validate_runtime(control_rows, sampler_rows, pid, executable, elf):
    """One Rust-std coexistence smoke, without symbol/performance attribution."""
    runtime = [r for r in control_rows if r["type"] == "rust_runtime"]
    require(len(runtime) == 2 and {r["role"] for r in runtime} == {"owner", "helper"},
            "missing Rust runtime owner/helper records")
    owner = next(r for r in runtime if r["role"] == "owner")
    require(owner["tid"] == pid and len({r["tid"] for r in runtime}) == 2, "Rust runtime TID mismatch")
    for r in runtime:
        require(r["version"] == 1 and r["pid"] == pid and r["cpu"] == 14 and r["affinity_cpus"] == [14],
                "Rust runtime placement/version mismatch")
        require(r["altstack_sp"] > 0 and r["altstack_size"] >= 2048 and r["altstack_flags"] == 0,
                "Rust std alternate stack not enabled on normal-stack query")
    events = [r for r in control_rows if r["type"] == "rust_phase"]
    require(len(events) == 2 and [r["event"] for r in events] == ["begin", "end"]
            and all(r["phase"] == "rust_owner_busy" for r in events), "Rust busy phase mismatch")
    require(events[0]["mono_ns"] < events[1]["mono_ns"]
            and events[1]["owner_cpu_ns"] - events[0]["owner_cpu_ns"] >= 250000000
            and events[1]["work_units"] > events[0]["work_units"], "Rust busy phase incomplete")
    complete = one(control_rows, "rust_complete")
    require(complete["ok"] is True and complete["checksum"] == events[1]["checksum"],
            "Rust runtime did not join/terminate normally")
    startup, final = one(sampler_rows, "startup"), one(sampler_rows, "final")
    require(startup["version"] == 1 and startup["mode"] == "armed"
            and startup["interval_ns"] == startup["timer_interval_ns"] == final["timer_interval_ns"] == 1000000,
            "Rust smoke sampler configuration mismatch")
    require(all(startup[k] == pid for k in
                ("pid", "owner_tid", "creator_tid", "clock_owner_tid", "recipient_tid"))
            and final["terminal_tid"] == pid and final["structural_ok"] is True,
            "Rust smoke collector owner/structure mismatch")
    for row in (startup, final):
        for key, value in row.items():
            if key.endswith("_errno") or key in ("error_bits", "prior_handler_conflict", "prior_mask_blocked"):
                require(value == 0, "Rust smoke collector failure " + key)
    for key in ("overflow", "unexpected", "wrong_tid", "clock_failures", "negative_overrun", "handler_replaced"):
        require(final[key] == 0, "Rust smoke collector loss/conflict " + key)
    samples = [r for r in sampler_rows if r["type"] == "sample"]
    require(len(samples) >= 10 and final["delivered"] == final["recorded"] == final["dumped"] == len(samples),
            "Rust smoke samples incomplete")
    require([r["seq"] for r in samples] == list(range(len(samples)))
            and all(r["tid"] == pid and r["overrun"] >= 0 for r in samples), "Rust smoke sample identity mismatch")
    require(final["overruns"] == sum(r["overrun"] for r in samples)
            and final["overruns"] / len(samples) <= POLICY["maximum_nonblocked_overrun_fraction"],
            "Rust smoke excess/unaccounted overruns")
    require(any(events[0]["mono_ns"] <= r["mono_ns"] < events[1]["mono_ns"] for r in samples),
            "Rust smoke lacks busy-phase samples")
    maps = [r for r in sampler_rows if r["type"] == "map" and r["stage"] == "final"]
    require(maps, "Rust smoke mappings missing")
    main_samples = 0
    for sample in samples:
        location = code_location(sample["pc"], maps, executable, elf)
        require(location["module"] != "[unmapped]", "Rust smoke PC lacks captured mapping")
        if "load_bias" in location:
            require(location["load_bias"] == startup["main_load_bias"], "Rust smoke PIE bias mismatch")
            main_samples += 1
    require(main_samples > 0, "Rust smoke has no main-ELF sample")
    return {"runtime": runtime, "events": events, "complete": complete, "startup": startup,
            "final": final, "main_elf_samples": main_samples,
            "limit": "Rust std initialization/alternate-stack/normal-exit smoke only; no engine, function ranking or overhead claim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sampler-sha256", required=True)
    parser.add_argument("--control-sha256", required=True)
    parser.add_argument("--runtime-sha256", required=True)
    parser.add_argument("--cc", type=Path, default=Path("/usr/bin/cc"))
    args = parser.parse_args()
    require(args.output.is_absolute() and args.output.parent.is_dir() and not args.output.exists(),
            "output must be an absolute fresh directory with an existing parent")
    output = args.output.parent.resolve() / args.output.name
    sources = {"sampler.c": args.sampler_sha256, "control.c": args.control_sha256,
               "rust_runtime_control.rs": args.runtime_sha256}
    for name, expected in sources.items():
        require(len(expected) == 64 and sha(HERE / name) == expected, "source pin differs: " + name)
    require(args.cc.is_absolute() and args.cc.is_file(), "compiler must be an absolute existing file")
    tools = {"cc": args.cc.resolve(), "nm": Path("/usr/bin/nm"),
             "readelf": Path("/usr/bin/readelf"), "objdump": Path("/usr/bin/objdump"),
             "rustc": Path("/usr/bin/rustc")}
    require(all(p.is_file() for p in tools.values()), "missing compiler/ELF metadata tool")
    original_affinity = os.sched_getaffinity(0)
    require(H <= original_affinity, "runner must inherit the full housekeeping mask")
    output.mkdir()
    (output / "tmp").mkdir()
    for name in sources:
        (output / name).write_bytes((HERE / name).read_bytes())
        require(sha(output / name) == sources[name], "copied source differs from frozen input")
    environment = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "TMPDIR": str(output / "tmp")}
    binary, library = output / "control-pie", output / "owner-sampler.so"
    runtime_binary = output / "rust-runtime-pie"
    common = [str(tools["cc"]), "-std=gnu11", "-O2", "-g", "-Wall", "-Wextra"]
    build_commands = [
        common + ["-fPIE", "-pie", "-pthread", str(output / "control.c"), "-o", str(binary)],
        common + ["-fPIC", "-shared", "-pthread", "-Wl,-z,now", str(output / "sampler.c"),
                  "-ldl", "-lrt", "-o", str(library)],
        [str(tools["rustc"]), "--edition=2021", "-C", "opt-level=2", "-C", "debuginfo=1",
         "-C", "panic=abort", "-C", "target-cpu=x86-64", "-C", "relocation-model=pic",
         "-C", "link-arg=-pie", str(output / "rust_runtime_control.rs"), "-o", str(runtime_binary)],
    ]
    plan = {"schema": "rook2-owner-sampler-control-plan-v1", "policy": POLICY,
            "rates_us": RATES_US, "runs": ["unloaded", "disarmed", "armed-1000", "armed-1370", "rust-armed-1000"],
            "sources": sources, "runner_sha256": sha(Path(__file__)),
            "tools": {k: {"path": str(p), "sha256": sha(p)} for k, p in tools.items()},
            "build_commands": build_commands, "owner_and_helper_cpus": CPUS,
            "housekeeping_cpus": sorted(H), "initial_child_affinity": [14],
            "original_runner_affinity": sorted(original_affinity),
            "runner_identity": {"pid": os.getpid(),
                "proc_starttime_ticks": int(Path("/proc/self/stat").read_text().rsplit(")", 1)[1].split()[19])},
            "scope": "synthetic control only; no engine, PGO, installation, PMU or host settings"}
    write_json(output / "plan.json", plan)
    result = {"schema": "rook2-owner-sampler-control-result-v1", "ok": False,
              "failure": None, "build": [], "metadata": [], "runs": [], "restored_affinity": None}
    start = time.monotonic()
    deadline = start + POLICY["whole_seconds"]
    try:
        os.sched_setaffinity(0, H)
        build_deadline = min(deadline, time.monotonic() + POLICY["build_seconds"])
        for index, command in enumerate(build_commands):
            r = run_command(command, output / ("build-" + str(index)), environment, H,
                            POLICY["build_seconds"], build_deadline)
            result["build"].append(r)
            require(r["failure"] is None, "build stage failed; no retry")
        for name, expected in sources.items():
            require(sha(output / name) == sha(HERE / name) == expected, "source changed during build")
        result["artifacts"] = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size}
                               for p in (binary, library, runtime_binary)}
        texts = {}
        metadata_commands = (
            ("symbols", [str(tools["nm"]), "--format=posix", "-S", "--defined-only", str(binary)]),
            ("elf", [str(tools["readelf"]), "-lW", str(binary)]),
            ("sampler-symbols", [str(tools["nm"]), "--format=posix", "-S", "--defined-only", str(library)]),
            ("sampler-handler", [str(tools["objdump"]), "-d", "-w", "--disassemble=handler", str(library)]),
            ("sampler-dynamic", [str(tools["readelf"]), "-dW", str(library)]),
            ("runtime-elf", [str(tools["readelf"]), "-lW", str(runtime_binary)]),
            ("rustc-version", [str(tools["rustc"]), "--version", "--verbose"]),
        )
        for name, command in metadata_commands:
            r = run_command(command, output / name, environment, H, POLICY["metadata_seconds"], deadline)
            result["metadata"].append(r)
            require(r["failure"] is None, "ELF metadata stage failed")
            texts[name] = (output / name / "stdout.txt").read_text()
        elf = elf_description(texts["symbols"], texts["elf"])
        write_json(output / "elf-description.json", elf)
        result["handler_admission"] = admit_handler(texts["sampler-symbols"],
            texts["sampler-handler"], texts["sampler-dynamic"])
        write_json(output / "handler-admission.json", result["handler_admission"])
        configs = [("unloaded", None, RATES_US[0]), ("disarmed", "disarmed", RATES_US[0])]
        configs += [("armed-" + str(rate), "armed", rate) for rate in RATES_US]
        for name, mode, rate in configs:
            run_directory = output / name
            env = dict(environment)
            if mode:
                env.update(LD_PRELOAD=str(library), OWNER_SAMPLER_MODE=mode,
                           OWNER_SAMPLER_OUTPUT=str(run_directory / "samples.jsonl"),
                           OWNER_SAMPLER_INTERVAL_US=str(rate))
            r = run_command([str(binary)], run_directory, env, {14}, POLICY["run_seconds"], deadline)
            entry = {"name": name, "mode": mode, "interval_us": rate, "process": r}
            result["runs"].append(entry)
            require(r["failure"] is None, "synthetic life failed; no retry")
            require((run_directory / "stderr.txt").stat().st_size == 0,
                    "unexpected native diagnostic on stderr")
            entry["control"] = validate_control(rows(run_directory / "stdout.txt", POLICY["stdout_cap_bytes"]), r["pid"], mode)
            report = run_directory / "samples.jsonl"
            if mode:
                entry["sampler"] = validate_sampler(rows(report, POLICY["report_cap_bytes"]),
                    entry["control"], mode, rate, binary, elf)
            else:
                require(not report.exists(), "unloaded life unexpectedly emitted sampler output")
            write_json(run_directory / "validation.json", entry)
        result["overhead"] = overhead_summary(result["runs"])
        require(all(r["gross_overhead_gate_passed"] for r in result["overhead"]["observations"]),
                "gross elapsed/work-rate overhead gate failed")
        runtime_directory = output / "rust-armed-1000"
        runtime_environment = dict(environment, LD_PRELOAD=str(library), OWNER_SAMPLER_MODE="armed",
            OWNER_SAMPLER_OUTPUT=str(runtime_directory / "samples.jsonl"), OWNER_SAMPLER_INTERVAL_US="1000")
        r = run_command([str(runtime_binary)], runtime_directory, runtime_environment, {14},
                        POLICY["run_seconds"], deadline)
        result["rust_runtime"] = {"process": r}
        require(r["failure"] is None and (runtime_directory / "stderr.txt").stat().st_size == 0,
                "Rust runtime smoke failed; no retry")
        result["rust_runtime"]["validation"] = validate_runtime(
            rows(runtime_directory / "stdout.txt", POLICY["stdout_cap_bytes"]),
            rows(runtime_directory / "samples.jsonl", POLICY["report_cap_bytes"]),
            r["pid"], runtime_binary, elf_description("", texts["runtime-elf"], control=False))
        write_json(runtime_directory / "validation.json", result["rust_runtime"])
        require(time.monotonic() < deadline, "whole-stage deadline exceeded")
        result["ok"] = True
    except BaseException as error:
        result["failure"] = repr(error)
    finally:
        result["runner_identity"] = plan["runner_identity"]
        identities = [(str(HERE / name), expected) for name, expected in sources.items()]
        identities += [(str(output / name), expected) for name, expected in sources.items()]
        identities += [(v["path"], v["sha256"]) for v in plan["tools"].values()]
        identities += [(str(Path(__file__).resolve()), plan["runner_sha256"])]
        result["post_identity"] = []
        for path, expected in identities:
            try:
                observed = sha(path)
                result["post_identity"].append({"path": path, "expected": expected, "observed": observed})
                require(observed == expected, "identity changed: " + path)
            except BaseException as error:
                result["ok"] = False
                result["failure"] = result["failure"] or repr(error)
        try:
            os.sched_setaffinity(0, original_affinity)
            result["restored_affinity"] = sorted(os.sched_getaffinity(0))
        except BaseException as error:
            result["ok"] = False
            result["failure"] = result["failure"] or ("affinity restoration failed: " + repr(error))
        result["elapsed_seconds"] = time.monotonic() - start
        write_json(output / "result.json", result)
    print(json.dumps({"ok": result["ok"], "output": str(output), "failure": result["failure"]}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    def terminate(signum, frame):
        raise InterruptedError("runner received signal " + str(signum))

    signal.signal(signal.SIGTERM, terminate)
    raise SystemExit(main())
