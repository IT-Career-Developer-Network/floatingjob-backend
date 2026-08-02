---
name: dependencies
description: Use when adding, updating, removing, or auditing a package dependency, or when about to edit package.json / pyproject.toml / Cargo.toml / go.mod / build.gradle / composer.json / Gemfile or their lockfiles. Covers which package-manager CLI to use, how to detect it, and the narrow cases where hand-editing a manifest is allowed.
---

# Dependency management

Manage dependencies through the ecosystem's CLI, not by hand-editing manifest files. This applies to adding, updating, and removing packages.

Hand-editing a manifest skips lockfile resolution, so the declared version and the installed tree drift apart and the next install produces a different result than the one that was tested.

## Steps

1. Detect the package manager from the lockfile before running anything: `pnpm-lock.yaml` -> pnpm, `yarn.lock` -> yarn, `bun.lockb`/`bun.lock` -> bun, `package-lock.json` -> npm, `uv.lock` -> uv, `poetry.lock` -> poetry. Never switch the project to a different package manager on your own.
2. Run the CLI command for the operation. Common equivalents:
   - **Node**: `npm install|uninstall|update <pkg>`, `pnpm add|remove|update <pkg>`, `yarn add|remove|up <pkg>`, `bun add|remove|update <pkg>`. Use `-D` / `--save-dev` for dev dependencies.
   - **Python**: `uv add|remove <pkg>`, `poetry add|remove|update <pkg>`, `pip install|uninstall <pkg>`.
   - **Rust**: `cargo add|remove|update <pkg>`.
   - **Go**: `go get <pkg>@<version>`, `go get <pkg>@none` to remove, then `go mod tidy`.
   - **Others**: `bundle add|remove`, `composer require|remove|update`, `dotnet add|remove package`, `gradle`/`mvn` dependency goals.
3. Let the CLI resolve the version. Do not pin an exact version unless the user asked for one or the project's existing entries are pinned.
4. Report what the CLI actually installed. The resolved version may differ from what was requested.

## Direct editing

Editing a manifest by hand is allowed only when the CLI genuinely cannot express the change, such as:

- Fields with no CLI equivalent: `resolutions`, `overrides`, `pnpm.patchedDependencies`, workspace/catalog definitions, `[tool.*]` config blocks, scripts, engines, metadata.
- Bulk or mechanical rewrites across many entries where per-package CLI calls are impractical.
- No network access, or the CLI is unavailable in the environment.

In those cases, state which constraint applied, make the edit, then run the package manager's install/sync command so the lockfile catches up.
