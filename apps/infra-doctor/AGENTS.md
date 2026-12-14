# InfraDoctor maintenance

- Use `infra-doctor-v01` as the base for this application. Read the root AGENTS.md for shared NETLAB constraints and review DEVELOPMENT.md before continuing.
- Reuse existing collectors and preserve the CLI and JSON contracts. Keep Python 3.10 support.
- Gather diagnostics without changing host, container, cloud or network-device configuration. Keep active probes explicit and limited to authorized targets. App-owned incident records may be written by explicit user action.
- Treat missing permissions, unavailable commands and incomplete evidence as unknown. Label mocks, simulations, imported evidence and live observations.
- Complete stages in DEVELOPMENT.md order. For each stage, run its tests and the full regression suite, fix failures and record results and pending real-environment checks.
- Record upstream sources and licensing decisions. Preserve notices when reusing licensed code. Keep credentials, customer evidence and private diagnostic output out of commits.
- Submit changes to a review branch and PR. Run `python -m unittest discover -s apps/infra-doctor -v` and `python apps/infra-doctor/doctor.py labs` from the repository root.
