# Contributing

Pinzit is a trace analysis prototype. Start with a synthetic fixture and a failing regression test. Keep the CLI dependency-free unless the maintainer explicitly approves a parser or dependency change.

Run cargo test --locked and cargo build --release --locked. Run python3 scripts/verify_evidence.py for the actual CLI report and benchmark checks. For the browser, run npm ci and npm run build:guard from web/. Attach the exact CI run to your PR. Do not submit private production traces.

Good first changes: add valid/invalid OTLP fixtures, test trace boundary conditions, document supported input shapes, or improve a report's accessibility. A PASS means the supplied rules passed on the supplied trace, not that a real industrial system is safe.
