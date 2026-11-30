# Agent improvement log

**Project domain:** Project infrastructure

This is a short **inbox of unresolved, actionable improvements**, not an
implementation history or a second backlog. Git history preserves retired
entries.

1. Before adding an entry, check for an existing owner in the current
   documentation and [TODO.md](TODO.md). Do not duplicate tracked work.
2. Record only a concrete next action, affected area, supporting evidence, and
   its disposition (`proposed` or `deferred`). Keep uncertain findings explicit.
3. Once implemented, declined, or superseded, **delete the entry in the same
   commit**. When accepted work is transferred to TODO, remove the entry
   after preserving its actionable scope there. Transfer lasting decisions to
   the canonical documentation owner, not an archive of completed log entries.
4. Mention new unresolved items during handoff. Never reuse an assigned ID:
   increment the next-ID marker when creating a new entry.

**Next ID:** `AI-0027`

## Open improvements

- **AI-0026 (proposed):** Review the whole-file `pyproject.toml` fingerprint in
  `src/infinity_db/build_provenance.py`. The PEP 639 migration for GitHub
  issue #38 changes packaging metadata without changing database generation,
  but currently invalidates the complete database build input envelope.
  Evaluate a conservative semantic fingerprint for build-relevant fields,
  with tests proving packaging-only changes do not force regeneration and
  actual builder/dependency changes still invalidate the publication. Preserve
  compatibility and existing exact provenance until the policy is reviewed.
