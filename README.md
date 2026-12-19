# Codex Quality of Life

One discoverable Codex skill with six bundled workflows: timing/calibration, desktop progress and previews, system explanations, conversation visualization, saved Plan, and the CLI statusline. The optional companion module adds evidence review, browser checks, writing polish and explicit settings work. No other skill installation is required; app-specific rendering and UI controls still depend on what the current host exposes.

## Install and use

Copy this entire folder as `codex-quality-of-life` into `.agents/skills/` for one project or `~/.agents/skills/` for your user. In a new Codex session, invoke `$codex-quality-of-life` and name the task or surface. Update an existing installation deliberately rather than installing a duplicate. This bundle does not install hooks, activate a footer provider, change settings, or ship any live timing database.

Python 3 and its standard library are needed for the timer, but not the text workflows or offline example visual. Timer state is machine-local and outside the repository by default.

## References

- [OpenAI’s public skill packaging guide](https://developers.openai.com/plugins/build/skills)
- [Instructions for project- and user-scoped Codex skills](https://developers.openai.com/api/reference/cli)
- [Codex Plan and milestone guidance](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex)
- [Codex configuration reference](https://developers.openai.com/codex/config-reference)

Run `python3 -B -m unittest discover -s tests -v` to exercise the local bundle.
