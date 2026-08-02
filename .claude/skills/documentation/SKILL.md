---
name: documentation
description: Use before writing or editing repository prose such as Markdown, README sections, docstrings, and code comments. This includes prose written on your own initiative during other work, not only when documentation was requested. Prevent redundant or stale documentation by keeping observable facts in the repository and documenting intent, rationale, constraints, behavior, and non-obvious relationships. Also invoke directly to audit existing documentation for unnecessary prose.
---

# Documentation

The repository is the source of truth for observable facts.
Documentation is for information that cannot be reliably inferred from the
repository itself.

## Rules

### Do not state the obvious

Do not document:

- current package, module, file, or directory inventories
- current counts of applications, services, modules, or files
- values copied from configuration or source files (name the declaring file
  instead)
- directory structures that add no semantic meaning
- comments that merely restate the code
- summaries that merely repeat headings
- content added only to fill a template

Bad:

> The `packages/` directory currently contains one package.

Bad:

> There are currently three service modules.

If the reader can verify the statement by inspecting the repository, omit it.

If a passage only stays correct when someone remembers to update it after
unrelated work, delete the passage. Writing a "keep this in sync" note is the
clearest sign the passage is derived.

### Prefer meaning over state

Document a component's role, responsibility, boundary, behavior, or rationale,
not merely its existence.

Bad:

> `packages/` contains the API package and shared utilities.

Good:

> `packages/` contains reusable code shared across deployable applications.

Document:

- why something is done the way it is
- architectural intent
- constraints and invariants
- non-obvious behavior
- relationships between components
- intentional absences
- workarounds and their reasons

### Avoid stale state

Do not use `currently`, `for now`, `not yet`, `still`, or equivalent phrases
(`현재는`, `지금은`, `일단`, `아직`, `여전히`) merely to describe observable
repository state.

Temporal language is valid when time itself is meaningful, such as migrations,
deprecations, temporary workarounds, or compatibility periods.

It is also valid when an absence is the reason behind an instruction and browsing
the repository cannot confirm it. Not finding something is indistinguishable from
not having looked hard enough.

### Do not speculate

Do not invent future plans, hypothetical architecture, extensibility, or
rationale that is not supported by the repository or explicit requirements.

If the reason is unknown, ask rather than inventing one.

### Comments

Comments should explain why code behaves in a non-obvious way.

Do not restate what the code, name, type, or signature already communicates.

## Boundary with decision-record

Both skills answer "why is this the way it is". What separates them is whether
alternatives were compared.

Hand the writing to the decision-record skill when any of these holds:

- two or more candidates were weighed and one was chosen
- an approach was tried, failed, and the next person should not repeat it
- a trade-off was knowingly accepted

Everything else stays here: a constraint that had no alternative, what a
component is responsible for, how something behaves, a relationship the code
does not reveal.

Do not absorb a rejected alternative into `docs/*.md` or a README. Prose here is
maintained to match the present, so the rejected branch gets edited away the
next time the surrounding text is touched. Only a record preserves it.

Inside `docs/decisions/`, the decision-record skill owns the procedure and the
section structure, and the sentence-level rules here still apply.

## Decision test

Before adding prose, ask:

> Can the reader determine this by inspecting the repository?

If yes, omit it.

If it explains **why, how, constraints, expected behavior, or a non-obvious
relationship**, keep it.

When in doubt, prefer deletion over redundant documentation.

## Audit mode

When explicitly asked to review documentation:

1. Inspect the document and relevant repository context.
2. Report redundant or stale passages as `file:line - category - text`.
3. Propose deletion or a meaning-preserving rewrite for each.
4. Do not edit until the user approves.
