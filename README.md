# Codex Quality of Life

Track a Codex task from the first time estimate to the final check. This skill brings a task timer, progress reports, local previews and CLI statusline guidance into one place.

## Install in a Codex project

From the project root, use Node.js and the [skills CLI](https://github.com/vercel-labs/skills). The first command lists the available skill. The second installs it in this project.

```sh
npx skills add EcruandIndigo/codex-quality-of-life --list
npx skills add EcruandIndigo/codex-quality-of-life -a codex --skill codex-quality-of-life
```

Prefer a manual install? [Download the v1.0.0 ZIP](https://github.com/EcruandIndigo/codex-quality-of-life/releases/download/v1.0.0/codex-quality-of-life-v1.0.0.zip), extract it and place the `codex-quality-of-life` folder in `.agents/skills/`. For all projects, use `~/.agents/skills/` instead. Choose one location and back up an existing copy before replacing it.

Start a new Codex session in your project.

## Try it

> $codex-quality-of-life Track this task. Show the next milestone and estimated time remaining. When it finishes, compare the estimate with the actual duration.

| Goal | Workflow |
|---|---|
| Compare estimates with elapsed work | [Task timing](references/timing.md) |
| Show progress or reopen a local preview | [Desktop controls](references/desktop.md) |
| Explain a system with a diagram | [System explanation](references/explanation.md) |
| Compare scenarios in a conversation | [Visualizations](references/visualization.md) |
| Save a proposal for review | [Plans](references/plan.md) |
| Configure the terminal footer | [CLI statusline](references/statusline.md) |

The [companion guide](references/companions.md) covers evidence review, browser checks, writing and settings. The timer uses Python 3 and stores its history locally outside the repository by default. You can use the text workflows and [offline comparison example](assets/comparison.html) without Python.

Desktop features depend on your Codex client. Installation leaves hooks, settings and the CLI footer unchanged.

## References

- [OpenAI’s public skill packaging guide](https://developers.openai.com/plugins/build/skills)
- [Instructions for project- and user-scoped Codex skills](https://developers.openai.com/api/reference/cli)
- [Codex Plan and milestone guidance](https://developers.openai.com/blog/run-long-horizon-tasks-with-codex)
- [Codex configuration reference](https://developers.openai.com/codex/config-reference)

Run `python3 -B -m unittest discover -s tests -v` to exercise the local bundle.

---

**Related tools** · [Codex Usage Widget](https://github.com/EcruandIndigo/codex-usage-widget) · [Gauntlet Loop](https://github.com/EcruandIndigo/gauntlet-loop) · [All six projects](https://github.com/EcruandIndigo#readme)
