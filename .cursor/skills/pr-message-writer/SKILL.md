---
name: pr-message-writer
description: Draft summarized PR bodies with no file references. Title is always the git branch name. Always include Evidence and a Screen recordings and screenshots subsection. Use when the user invokes /pr-message-writer, opens a PR, or asks for a PR description.
---

# PR message writer

When this skill is used (including `/pr-message-writer`), follow `.cursor/agents/pr-message-writer.md`.

## Required output shape

- **PR title is always the current branch name** (verbatim from `git branch --show-current`).
- **Summarized** PR body: why and behaviour, not an implementation dump.
- **No file references** in the body (no paths, filenames, or path-like backticks).
- **Always** a `## Evidence` section.
- **Always** a `### Screen recordings and screenshots` subsection **under** Evidence.

```markdown
## Summary

## Behaviour

## Test plan

## Risk / rollout

## Evidence

### Screen recordings and screenshots
```

Default PR base is `develop`.
