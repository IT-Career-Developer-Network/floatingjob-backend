---
name: decision-record
description: Use when a technical decision has just been settled and needs to be recorded, when the user asks to write or update an ADR or decision record, when marking an existing decision superseded or deprecated, or when judging whether a decision warrants a record at all. Also use before adding a file under docs/decisions/ or editing DECISIONS.md.
---

# Decision records

`DECISIONS.md` holds the recording criteria and the index. `docs/decisions/`
holds one file per decision. This skill covers the procedure; **`DECISIONS.md`
is the source of truth for when to record and how files are named.** Read it
first and do not restate its rules here or in the record.

## Steps

### 1. Decide whether to record at all

Apply the criteria in `DECISIONS.md`. A decision that fails them does not get a
file, even when the user is enthusiastic about the topic.

Say so plainly when a decision does not qualify, name which exclusion it falls
under, and propose where the rationale belongs instead - a code comment next to
the thing it explains, or nothing at all.

### 2. Check that the decision has actually been made

A record is written for a decision that is settled, not for one being formed.
Writing it early turns an open comparison into a commitment nobody made.

- Do not create an `accepted` record until the user has explicitly settled the
  decision, or the repository change implementing it is complete.
- Do not create a `proposed` record for exploratory discussion unless the user
  asks for the proposal to be recorded, or the workflow requires proposals to
  be recorded.
- While candidates are still being compared or evaluated, do not create a
  record at all.

### 3. Check what already exists

Read the index table in `DECISIONS.md` and the frontmatter of any related
record before writing.

- An `accepted` record that already covers the decision cannot be edited to
  carry the new one. It takes a new record instead, under Status transitions
  below.
- A decision that is a direct consequence of an existing record usually belongs
  in that record's `Consequences`, not in a new file.
- A record still in `proposed` can be edited freely.

### 4. Draft from the template

Copy `template.md` from this skill's directory into `docs/decisions/`. It
prompts for what each section carries. Keep the section order, and delete
sections you have nothing to put in rather than padding them.

The prompts are easy to satisfy while still producing a useless record. What
each one is actually guarding against:

**Context** - hindsight makes the decision look more obvious than it was, which
is exactly what destroys the record's value for someone re-evaluating it later.

**Decision** - a record of what was done goes stale the moment anything moves.
A standing rule still reads correctly a year later.

**Alternatives Considered** - this is the first section dropped when writing in
a hurry, and the only one that stops the next person repeating an investigation
that already failed.

**Consequences** - a record listing only benefits has not recorded a trade-off,
and a decision without a trade-off probably did not need a record.

### 5. Register it

Add a row to the index table in `DECISIONS.md`. The description says what the
decision is and why it mattered, not just the title again.

## Writing rules

- Name the declaring file rather than copying values out of it. Configuration
  drifts; a record that quotes it goes stale silently.
- Cite what was actually verified. Claiming something was checked must mean a
  command was run, an upstream document was read, or a source file was
  inspected, and the record should say which one. Reasoning alone does not
  count as verification.
- Keep the language consistent with the records already in `docs/decisions/`.

## Status transitions

`proposed` -> `accepted` when the decision is settled and the change is in the
repository.

`accepted` -> `deprecated` when the decision no longer applies and nothing
replaced it.

`accepted` -> `superseded` when a later record replaces it. Link both
directions, because each one answers a different reader:

- The superseded record links forward to its replacement on the first line of
  `Context`. Someone who lands on the stale record is warned before reading any
  of it.
- The replacement record names what it supersedes on the first line of its own
  `Context`. The new record then opens with what it is overturning.

On the superseded record, change the frontmatter and add that one link. The
rest of the body of an `accepted` record stays as written, including the parts
that later turned out to be wrong - that is the history the log exists to keep.

## When there is no index

If `DECISIONS.md` does not exist, look for an existing convention in the
repository first: an `adr/` or `docs/decisions/` directory, records under
another name, or criteria written into a contributing guide.

Do not invent recording criteria and do not create an index without that
context. Established criteria for what deserves a record are a matter of
published practice and of what this project has already agreed to, not
something to derive on the spot. Report what was found and ask.
