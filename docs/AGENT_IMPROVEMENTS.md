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

**Next ID:** `AI-0028`

## Open improvements

### AI-0027 — Exclude tooltip copy from Unit presentation verification

- **Disposition:** proposed.
- **Evidence:** the focused 320px Indigo Spec-Ops parity test
  (`test_army_update_native_profiles_costs_and_ava_in_browser[army02-04-dark-320]`)
  failed to match its PanOceania Army section. The unchanged
  `availabilityBadges()` renderer appends tooltip content inside the summary,
  while `DOM_SNAPSHOT` uses raw `textContent` for the expected Army name and
  labels. Hidden tooltip copy is included in that value regardless of CSS.
- **Next action:** verify the failure against the base checkout and make the
  browser parity helpers compare the semantic visible names and labels without
  tooltip copy. Keep independent tooltip accessibility checks.
