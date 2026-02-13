---
description: Push commits to remote with automatic GitHub issue creation for untested features.
allowed-tools: Read, Bash(git *), Bash(gh *)
---

# Smart Push

Push changes to remote with automatic GitHub issue creation for untested features.

## Process

1. **Check status:**
   ```bash
   git status
   git log origin/main..HEAD --oneline
   ```

2. **Check for untested features in commits:**
   - If `feat:` commits found → suggest creating issue with label `untested`
   - If `[UNTESTED]` in commit message → create issue automatically

3. **Push to remote:**
   ```bash
   git push origin <branch>
   ```

4. **Create issues for untested (if needed):**
   ```bash
   gh issue create --title "[Untested] <feature>" \
       --body "## New Feature\n\n<description>\n\n## Test Checklist\n- [ ] ...\n\n## Commits\n- <commit hash>" \
       --label "untested"
   ```

## Arguments

$ARGUMENTS - Optional: branch name (default: current branch)

## Example Usage

```
/push
/push feature/user-auth
```

## Pre-push Checks

Before pushing, verify:
- [ ] All commits have meaningful messages
- [ ] No WIP commits
- [ ] Branch is rebased on main (if feature branch)
- [ ] Tests pass locally

## Force Push Warning

If force push is needed:
1. **Never** on main/master
2. On feature branches — only with `--force-with-lease`
3. Warn the user about risks

## After Push

1. Verify remote: `git log origin/<branch> -3`
2. If issues created, show links
3. If PR exists — update it: `gh pr view`

## Create PR (optional)

If this is a feature branch ready for review:

```bash
gh pr create --title "<title>" --body "## Summary\n\n## Test Plan\n\n## Related Issues"
```
