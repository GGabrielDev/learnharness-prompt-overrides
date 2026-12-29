# LearnHarness Prompt Overrides

A drop-in collection of prompt overrides for [LearnHarness](https://github.com/amosblomqvist/learnharness) covering the `shared`, `teacher`, `prober`, `practice`, and `side-chat` agent prompts.

## Credits and provenance

These overrides are based on the prompt collection by **amogh (eclyon)** shared in the LearnHarness Discord (**Eero Alvar's Discord**).

That collection is based on the research paper:

> Clark, Martin, and Mahowald (2026), *Why is AI-generated language so hard to understand?* — [arXiv:2610.29162](https://arxiv.org/abs/2610.29162)

### Personal addition: generating distractors by modifying the correct answer

**Personal addition by Gabriel Ramos ([@GGabrielDev](https://github.com/GGabrielDev)):** the **teacher** and **question** prompts include additional override rules designed to create better multiple-choice questions by **modifying the correct answer** into plausible distractors rather than inventing wrong answers from scratch.

The pre-modification backup of the overrides (taken on 2026-12-26, before the current rewrite) did not yet contain this rule. In that backup, `shared/20-question-tools.md` asked the model to "Generate 6–8 candidate distractors internally" from separate learner errors and then choose three; it never required deriving an option from the correct answer. The current version adds:

> **Build distractors by mutating the correct claim toward a specific misconception, not by padding or parodying it.**

The surrounding selection rules were tightened to keep all options symmetrical (plain claims, same structure, level of detail, tone, length, and symmetric formatting, with no asymmetric bolding). The teacher check and prediction prompts (`teacher/30-question-principles.md` and `teacher/28-predictions.md`) route multiple-choice authoring through that shared question-tool gate, so the mutation rule applies to both teaching checks and predictions. This change is part of this repository's personal additions on top of the base collection, not part of the upstream LearnHarness defaults or the pre-modification backup.

The prompt files are overrides for the modular prompt segments shipped with LearnHarness. LearnHarness itself is licensed under AGPL-3.0; this repository includes that license in [`LICENSE`](LICENSE).

## What is included

```
prompts/
├── shared/       (10 files)
├── teacher/      (8 files)
├── prober/       (1 file)
├── practice/     (2 files)
└── side-chat/    (2 files)
```

Highlights:

- Rewritten, natural-prose versions of all 23 prompt segments, with explicit anti-compression guidance so long multi-turn sessions stay readable.
- Stronger teacher and question authoring rules, including the multiple-choice distractor generation change described above.
- Thoroughness and mastery gates for teaching and practice sessions: more concrete examples before checks, minimum checks per node, repair-and-recheck, fresh-surface retests, and full-session retest coverage.
- Every tool name, parameter, and contract from LearnHarness is preserved.

Tested against LearnHarness `0.9.3`.

## Quick installation

### Linux / macOS

```bash
git clone https://github.com/GGabrielDev/learnharness-prompt-overrides.git
cd learnharness-prompt-overrides
./install.sh
```

`install.sh` uses the Python 3 installer (`install.py`). Preview first with:

```bash
./install.sh --dry-run
```

If LearnHarness uses a custom data directory, pass it explicitly:

```bash
./install.sh --data-dir /path/to/LearnHarness/data
```

or set `LH_DATA_DIR=/path/to/LearnHarness/data` before running it.

### Windows (PowerShell)

```powershell
git clone https://github.com/GGabrielDev/learnharness-prompt-overrides.git
cd learnharness-prompt-overrides
.\install.ps1
```

Use `-DryRun` to preview, or `-DataDir "C:\path\to\LearnHarness\data"` for a custom location.

### What the installer does

It auto-detects the LearnHarness data directory in this order:

1. `--data-dir` / `-DataDir` (or `LH_DATA_DIR`)
2. `~/Applications/LearnHarness/shared/data` (shared/VPS-style installs)
3. The packaged desktop app data directory:
   - Linux: `~/.config/LearnHarness/data`
   - macOS: `~/Library/Application Support/LearnHarness/data`
   - Windows: `%APPDATA%\LearnHarness\data`
4. `./data` (when running from a LearnHarness source checkout)

Then it:

- Backs up any existing `prompts/` directory and `settings.json`.
- Copies the `prompts/` tree into `<data-dir>/prompts/`.
- Merges the 21 prompt switches from [`settings.prompt-overrides.json`](settings.prompt-overrides.json) into the `agent.prompts` section of `<data-dir>/settings.json` without touching your other settings.

Restart LearnHarness if it is currently running.

## Manual installation

1. Copy the contents of `prompts/` into your LearnHarness data directory’s `prompts/` folder, for example:

   ```bash
   cp -r prompts/* ~/.config/LearnHarness/data/prompts/
   ```

2. Enable the overrides in LearnHarness under **Settings → Agent → Prompts**, or merge the `agent.prompts` switches from `settings.prompt-overrides.json` into your `<data-dir>/settings.json`.

An override is only used when **both** the override file exists **and** its `agent.prompts["<segment path>"]` switch is `true`.

## Uninstall / revert

The installer creates timestamped backups next to the affected files:

- `prompts.before-prompt-overrides-<timestamp>.backup`
- `settings.json.before-prompt-overrides-<timestamp>.bak`

Restore those backups (and restart LearnHarness), or simply delete the override files under `<data-dir>/prompts/` and turn the switches off in **Settings → Agent → Prompts**.

## Notes

- The two `side-chat` files are included for completeness, matching the prompt layout; LearnHarness reads the side-chat base from source, and only the 21 editable segment switches are set to `true` by the installer.
- Overrides for prompt segments that do not exist in your LearnHarness version are ignored; source defaults are used for segments that have no override file.
- Editing an override file does not rewrite an already-running agent’s instructions; it takes effect the next time an agent is constructed (restart LearnHarness or start a new turn/session as appropriate).
