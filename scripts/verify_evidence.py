"""Check actual release CLI outputs and measure repeatable synthetic workloads."""
import json
import os
import pathlib
import statistics
import subprocess
import time

root = pathlib.Path(__file__).resolve().parents[1]
out = root / "artifacts" / "evidence"
out.mkdir(parents=True, exist_ok=True)
binary = root / "target" / "release" / "pinzit"
config = root / "examples" / "pinzit.toml"


def invoke(trace, dest):
    return subprocess.run(
        [str(binary), "--trace", str(trace), "--config", str(config), "--outdir", str(dest)],
        capture_output=True, text=True, timeout=60,
    )


sample = root / "examples" / "trace.json"
first = invoke(sample, out / "example")
assert first.returncode == 0, first.stderr
report = json.loads((out / "example" / "pinzit_verdict.json").read_text())
assert report["summary"]["overall_verdict"] == "PASS"
for name in ("pinzit_stats.csv", "pinzit_constraints.csv", "pinzit_report.html"):
    assert (out / "example" / name).stat().st_size > 0

invalid = out / "empty.json"
invalid.write_text('{"resourceSpans":[]}')
assert invoke(invalid, out / "invalid").returncode == 2
assert not (out / "invalid").exists()
results = []
for n in (100, 1000, 5000):
    spans = [
        {"name": "system.recovery", "spanId": f"{i+1:016x}",
         "startTimeUnixNano": str(1_000_000_000 + i * 2_000_000),
         "endTimeUnixNano": str(1_001_000_000 + i * 2_000_000),
         "attributes": [{"key": "recovery.complete", "value": {"boolValue": True}}]}
        for i in range(n)
    ]
    trace = out / f"trace-{n}.json"
    trace.write_text(json.dumps({"resourceSpans": [{"scopeSpans": [{"spans": spans}]}]}))
    times = []
    for repeat in range(4):
        dest = out / f"run-{n}-{repeat}"
        before = time.perf_counter()
        result = invoke(trace, dest)
        elapsed = (time.perf_counter() - before) * 1000
        assert result.returncode == 0, result.stderr
        data = json.loads((dest / "pinzit_verdict.json").read_text())
        assert data["summary"]["parsed_span_count"] == n
        assert data["summary"]["overall_verdict"] == "PASS"
        if repeat:
            times.append(elapsed)
    results.append({"spans": n, "input_bytes": trace.stat().st_size,
                    "samples_ms": times, "median_ms": statistics.median(times)})
(out / "benchmark.json").write_text(json.dumps({
    "commit": os.environ.get("GITHUB_SHA"), "workload": "synthetic recovery-only spans",
    "toolchain": subprocess.check_output(["rustc", "--version"], text=True).strip(),
    "measure": "end-to-end process wall time, including report writes", "results": results,
}, indent=2) + "\n")
print((out / "benchmark.json").read_text())
