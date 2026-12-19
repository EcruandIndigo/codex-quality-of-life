# Timing and calibration

For substantial tracked work or a requested ETA, use one stable, non-sensitive ID per logical task (for example, `session:work-1`). Maintain a pending baseline from the actual steps left and allow for verification. Reuse the ID through steering, pauses and resumed turns; do not count each worker's run as another sample. The coordinator records wall time, not the sum of workers.

If a timer already exists for this task, keep that timer and ledger. On a Mac with an existing personal timing skill, verify its installed helper and existing ledger path with the task owner or the active session's established tracker; use that helper and existing ID rather than creating a duplicate. Never search unrelated databases or import live history into the repository. If no existing tracker has been verified, use this package's helper. Its default SQLite state lives under `$XDG_STATE_HOME/codex-quality-of-life/` (or `~/.local/state/codex-quality-of-life/`). Never place an explicit database in the checkout.

Run from the installed skill directory:

```sh
python3 scripts/timing.py start --id 'session:work-1' --kind code --size medium --minutes 15
python3 scripts/timing.py checkpoint --id 'session:work-1' --remaining-minutes 8
python3 scripts/timing.py status --id 'session:work-1'
python3 scripts/timing.py pause --id 'session:work-1'
python3 scripts/timing.py resume --id 'session:work-1'
python3 scripts/timing.py complete --id 'session:work-1'
```

Use an actual active-turn Unix timestamp for `--started-at` or `--resumed-at` only if its provenance and boundaries are known; otherwise omit it and identify the measurement as partial if setup time was missed. For a changed scope or unreliable measurement, set `--scope-changed` on a checkpoint to exclude the run from learning. Pause while blocked, complete only after acceptance checks, and use `cancel` for abandoned work. No autorun hooks are installed by the package.

The helper uses up to 30 eligible recent same-kind/same-size completions. Its median realized-to-estimated ratio scales future work, with a spread derived from comparable outcomes. Fewer than three samples produce a broad provisional range. If a range expires before completion, reassess; do not display zero as time left. Report a rounded range and sample count. When available, confidence means observed coverage of past first forecasts (including hit count and denominator), not a guarantee. Do not store prompts, account data, or credentials in timer IDs or kinds.
