# Optional verification, writing and settings

## Evidence-based review

For a consequential deliverable, list acceptance criteria and map each to a current observation of the same version being delivered. Verify the full user-visible path, not just a successful write or HTTP status. If a separate reviewer is warranted and available, give them the artifact and criteria without the builder's verdict. Repair blocking findings, rerun affected checks, and stop once the requested evidence passes. If an independent review could not run, say so; do not simulate it.

## Browser interaction checks

Use the actual intended preview, or a bounded test fixture when real writes are not approved. Check initial state, keyboard use, a representative action, its readback and a failed or empty state when consequential. Confirm viewport-specific issues at the requested size. Do not use browser results as proof of a native Codex UI state.

## Writing a handoff

Lead with the verified outcome. Follow with what changed, checks that matter, and the one next action or unresolved limit. Prefer exact names over vague status. Include file links only when the recipient has access. Avoid reporting raw logs or confidential details as proof.

## Explicit settings requests

Confirm which setting, scope and surface the user meant. Use the host's supported control, keep unrelated choices unchanged, and verify the effective result. Report only the setting you verified. This bundle never treats progress reporting as consent to change defaults, permissions, hooks or approval behavior.
