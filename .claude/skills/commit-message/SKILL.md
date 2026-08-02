---
name: commit-message
description: Generate Conventional Commits messages in English by analyzing the actual git diff. Use this skill whenever the user asks to write, generate, improve, or review a commit message, says "commit this", "write a commit message", asks what their commit message should be, or wants help splitting staged changes into separate commits - even if they never mention "Conventional Commits" by name. Also use it when reviewing whether an existing commit message matches the changes it describes.
---

# Commit Message Generator (Conventional Commits, English)

Generate accurate, well-formed Conventional Commits messages by reading the real diff - never from the user's verbal summary alone, because verbal summaries routinely omit incidental changes (config tweaks, lockfile updates, drive-by fixes) that belong in, or should be split out of, the commit.

## Workflow

Follow these steps in order.

### 1. Inspect the repository state

```bash
git status --short
git diff --staged --stat
git diff --staged
```

- If there are **staged changes**, analyze only those. Unstaged changes are out of scope unless the user says otherwise.
- If **nothing is staged** but there are unstaged changes, tell the user nothing is staged, then analyze the unstaged diff (`git diff`) and note that they need to stage before committing.
- If the diff is very large, use `git diff --staged --stat` first to map the shape of the change, then read the diff file-by-file (`git diff --staged -- <path>`) for the files that matter most.
- Check recent history for house style before writing: `git log --oneline -15`. If the repo consistently uses certain scopes or type casing, match it.

### 2. Understand the change before classifying it

Read the diff to answer, in your own analysis:
- What behavior changed, from the perspective of a user or caller of this code?
- Why was it likely changed? (Infer from the code; ask the user only if the intent is genuinely undecidable, e.g., a behavior change that could be either a fix or a deliberate new behavior.)
- Is there more than one logical concern in the diff?

### 3. Detect mixed concerns

If the staged diff contains **unrelated logical changes** (e.g., a new feature plus an unrelated bug fix, or a refactor plus a dependency bump), do not write one message that papers over it. Instead:

1. Say that the diff contains multiple concerns and list them.
2. Propose a split: which files/hunks go into which commit, with a suggested message for each.
3. Provide the staging commands for the split (e.g., `git reset`, then `git add <files>` per commit, or `git add -p` when hunks within one file must be separated).

Formatting-only churn (whitespace, import ordering) mixed into a substantive change is also a concern worth flagging, but a minor one - mention it rather than forcing a split.

### 4. Write the message

Output the message in a code block so it can be copied or piped directly:

```
<type>(<scope>): <subject>

<body - optional>

<footer(s) - optional>
```

**Never run `git commit` yourself unless the user explicitly asks you to commit.** The default deliverable is the message text.

## Format rules

### Type

Choose exactly one:

| Type | Use when |
|---|---|
| `feat` | New capability visible to a user or caller (new endpoint, option, behavior) |
| `fix` | Corrects broken behavior |
| `refactor` | Code restructuring with no behavior change |
| `perf` | Behavior-preserving change whose purpose is performance |
| `test` | Adds or fixes tests only |
| `docs` | Documentation only |
| `build` | Build system, dependencies, packaging |
| `ci` | CI/CD pipeline configuration |
| `chore` | Maintenance that touches no src/test behavior (tooling config, .gitignore) |
| `style` | Formatting only, no logic change |
| `revert` | Reverts a previous commit; reference it in the body |

Classification tie-breakers:
- Behavior changed for callers -> `feat` or `fix`, never `refactor`.
- Tests added alongside a feature/fix belong in that same `feat`/`fix` commit; `test` is only for test-only diffs.
- A dependency bump that exists to fix a vulnerability is `fix` (or `build` with a note), not blind `chore`.

### Scope

- Use a short noun for the affected area: a module, package, or domain.
- Derive scope from the directory/module structure in the diff, and prefer scopes already used in `git log`.
- Omit the scope when the change is genuinely cross-cutting rather than inventing a vague one like `(core)`.

### Subject

- Imperative mood: "add", "fix", "remove" - not "added", "fixes", "removing".
- Lowercase start, no trailing period.
- Aim for <= 50 characters; 72 is the hard ceiling.
- Describe the change itself, not the activity: `fix(auth): reject expired refresh tokens`, not `fix(auth): update token logic`.

### Body

Include a body when the subject alone cannot carry the "why" or the notable "what":
- Explain motivation and consequences, not a line-by-line narration of the diff.
- Wrap at 72 characters.
- Plain prose; bullet points are fine for genuinely enumerable items.

Skip the body for trivial, self-explanatory changes.

### Breaking changes

If the diff removes/renames public API, changes response shapes, alters config keys, or changes defaults in a caller-visible way:
- Add `!` after the type/scope: `feat(api)!: ...`
- Add a footer: `BREAKING CHANGE: <what breaks and what callers must do>`
- Both together, per the Conventional Commits spec.

### Footers

- Issue references when known: `Refs: #123` or `Closes: #123`. Ask for or use the ticket ID only if it appears in the branch name, the conversation, or the diff - do not invent one.
- `Revert` commits: `This reverts commit <sha>.` in the body.

## Examples

**Example 1 - simple feature:**

Diff: new `POST /users` route added to a Powertools resolver with a pydantic request model.

```
feat(users): add user creation endpoint

Validate request body with pydantic via enable_validation and
return 201 with the created user id.
```

**Example 2 - bug fix with why:**

Diff: connection creator now regenerates the IAM auth token instead of reusing a cached one.

```
fix(db): regenerate IAM token on connection creation

Cached tokens expire after 15 minutes, causing auth failures on
Lambda cold starts that reuse a frozen execution environment.
```

**Example 3 - breaking change:**

Diff: `GET /orders` response field `total` renamed to `total_amount`.

```
feat(orders)!: rename total to total_amount in order response

BREAKING CHANGE: clients reading `total` from GET /orders must
switch to `total_amount`.
```

**Example 4 - mixed concerns (do not merge into one message):**

Diff: adds a retry decorator to DB writes AND fixes an unrelated typo bug in the email validator.

Respond with the two concerns, a split plan (`git reset`, stage retry files -> commit 1, stage validator file -> commit 2), and a message for each:

```
feat(db): retry writes on serialization conflict
```

```
fix(validation): correct email regex anchor
```

## Quality checklist

Before presenting the message, verify:
- [ ] Type matches the *effect* of the change, not the files touched
- [ ] Subject is imperative, lowercase, <= 72 chars, no period
- [ ] Message covers everything in the staged diff - nothing in the diff is unexplained by the message
- [ ] No claim in the message that the diff does not support
- [ ] Breaking caller-visible changes carry `!` + `BREAKING CHANGE:`
