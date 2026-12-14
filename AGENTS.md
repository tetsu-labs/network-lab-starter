# NETLAB maintenance

This repository (tetsu-labs/network-lab-starter) is the ongoing source for the NETLAB network/AWS training application. Update it rather than creating another app or repository.

- Read the latest main and preserve existing changes before editing.
- Keep the 34-task/13-Lab plan, ten incident scenarios, AWS nine explanation topics, twelve DR questions and eighteen runbook fields.
- Preserve netlab.v1 records, drafts, evidence and portfolios. Import legacy AWS JSON with deduplication and conflict preservation; never overwrite user records silently.
- Keep network assessment statistics separate from AWS explanations and self-reported cloud tests.
- CCNA is the default priority, followed by Linux, AWS and Terraform.
- Do not imply simulated or self-reported output is verified AWS/Packet Tracer execution or professional experience.
- Run the README verification commands for relevant application changes.
- Code is stored here; private browser records and credentials must not be committed.
- GitHub commits do not automatically deploy to Sites. Publish a verified source revision separately when requested, preserving existing audience, and report the deployed revision.

## Concurrent development / corrected Packet Tracer material

- Treat the latest main as the integration baseline for every task. Inspect recent commits, open PRs and touched paths before changing files; never restore an old full tree, force-push main, or replace corrected material with an older snapshot.
- Preserve the corrected Packet Adventure Lab 0–33 integration introduced by commit a47a7384956343d5473cc92012ad8f153d87e698, including dist/practice-manual.js, practice-data.js, practice.js, practice.css, verify-integration.mjs and the source/revision notes. Later intentional corrections must be based on the newest versions, retain source provenance, and preserve IDs, scoring and saved-record compatibility.
- Coordinate with the Packet Tracer Lab thread/repository: check incoming corrections before editing shared content. If a conflict is found, reconcile the specific diff; do not resolve by blindly taking an older version. Keep unrelated changes isolated.
- Use a fresh branch from current main, narrowly scoped changes, a PR, and successful CI on the integrated revision before merging. Recheck main and PR head immediately before merge. Do not claim deployment or actual Packet Tracer testing from a GitHub merge.
