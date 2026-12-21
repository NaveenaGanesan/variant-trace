# Collaboration preferences

- Before changing any model-facing prompt, tool description, or report-schema field
  description, tell the user what will change, why, and how it will be evaluated.
  Prefer a concise before/after summary. Notification alone does not require a new
  approval step unless the user requests one or the action otherwise requires it.
- Avoid case-specific prompt rules, variant IDs, gene names, or expected answers
  added solely to improve the five development cases. Diagnose retrieval,
  validation, rendering, and reference-label issues before changing a prompt.
- Freeze instructions, schema, model/settings, and source payloads during an
  evaluation. Preserve hashes and original outputs. Evaluate general changes on
  cases that were not used to design the change, and report development-set tuning.
- Evidence-removal experiments are on hold. Do not implement or run them until the
  user resumes that work.
- After the separate test-set evaluation is completed and summarized, remind the
  user to reconsider evidence-removal experiments. The existing five-case
  development evaluation does not satisfy this milestone. This is a project
  milestone reminder, not a scheduled background notification.
  The separate 20-case evaluation was completed and summarized on 2026-12-21;
  the reminder was delivered with those results. Experiments remain paused.
- Keep session documents, credentials, and ignored local data out of commits.
