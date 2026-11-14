---
name       : bump-version
description: Skill used when a new release is needed
---

This is a monorepo with a `pixi.toml` tracking the project. The packages it is made of live in
`src/PACKAGE/` and you can find the corresponding `pyproject.toml` files there. These files hold the versions.

Use the @{run_command} tool to do a release bump for the main project and the packages. Follow these rules:

1. Find the latest tag with `git describe --tags --abbrev=0`. If none exists, use the first commit as the base and suggest v0.1.0.
2. Read the current version from `pixi.toml` and from each `src/PACKAGE/pyproject.toml`.
3. Make sure that the tag of the project and the version in `pixi.toml` are the same and bump the `toml` file.
4. For each package, list commits since that tag that touched it:
   `git log <tag>..HEAD --oneline --no-merges -- src/PACKAGE/`
   For the main project, list all commits since the tag.
5. If a package has no commits, leave it unchanged. Otherwise pick its next semantic version:
   - any breaking change (`!` after the type, or "BREAKING CHANGE") -> major
   - any `feat` commit -> minor
   - only fixes, chores, docs, refactors -> patch
   - before 1.0.0: breaking changes bump minor, everything else bumps patch
   The main project takes the highest bump among its packages and its own commits.
6. Stop and wait for my confirmation. Do not edit files, commit, tag, or push anything yet. When I ask you to execute 
the changes:

- Bump the versions
- Show me a concise plain-text tag message, show me something like:

```text
3.3.0

Version bumps:
- cal-rx-run3    : 3.2.0 -> 3.3.0
- dmu            : 0.3.5 -> 0.3.6
- fitter         : 0.0.1 -> 0.0.2
- hqm            : 0.0.1 -> 0.0.2
- root_stubs     : 0.0.1 -> 0.0.2
- rx_classifier  : 0.0.2 -> 0.0.3
- rx_common      : 0.0.7 -> 0.0.8
- rx_data        : 0.0.0 -> 0.0.1
- rx_efficiencies: 0.0.1 -> 0.0.2
- rx_plots       : 0.0.0 -> 0.0.1
- rx_selection   : 0.1.9 -> 0.1.10
- systematics    : 0.0.1 -> 0.0.2

Summary of changes:
- Workflows & tooling: Add Snakemake workflows for toys, NLLs, and systematic toys; add toy-plotting and bump-version skills; add froot, tyro, memray, duckdb-cli, and container tasks; expand CI/CD and pyrefly hooks.
- dmu: Add GPU checks, ConstraintMode context handling, parameter equality, and froot; fix save_nll path priority, 1D constraint merging, and FitResult ordering/serialization.
- fitter & hqm: Add toy-fit plotter, systematics/per-project toy CLI entries, tyro CLI flags for q2/mass/constraints, composite-block constraints, and high-q2 muon control-region fits; rename observable name to mass and update channel-dependent configs.
- rx_common: Add QsqDef, MassDef, composite Block helpers, and MisID/mass definitions for muon track swaps; refactor Mass enum per channel.
- rx_data & rx_selection: Save MCDT trees, add max_size limiting and lowercase PID variables; add q2-override context manager, public save_cutflow, and tyro CLI for jmanager_ihep; fix ROOT Filter and sample-emulator bugs.
- systematics & others: Parameterize toy output names in SystematicsCalculator; update cleanup cutflow configs, acceptance type annotations, and ROOT Display stub.

```
7. Write release notes, one section per package plus one for the main project:
   - Heading: `### <package> <new version>`. Skip packages with no changes.
   - Use these groups, in this order, and omit empty ones: Breaking changes, Features, Fixes, Other.
   - Sort commits by type: `feat` -> Features, `fix` -> Fixes,
     `chore`, `docs`, `refactor`, `perf`, `build`, `ci` -> Other.
     A commit with `!` or "BREAKING CHANGE" goes under Breaking changes only.
   - One bullet per user-visible change. Merge commits that belong to the same change
     (for example a feature and its follow-up fix).
   - Write each bullet in plain language, starting with a verb, describing what changed for the user.
     Don't copy the commit message and don't include hashes or type prefixes.
   - Skip commits that only change formatting, linting, typos or comments.
   - If a commit touched several packages, list it under each one.
   - If a commit message is too vague to describe, list it as "Unclear: <hash> <message>" so I can decide.

and DO NOT commit or stage anything. I will do the review in GIT myself.

# On permissions

- Do not ask permissions to run `git show --stat`

