# TaskFlow - working rules

`TaskFlow_Plan.txt` is the source of truth for this project. Read it, and
`README.md`, before starting any phase.

## Rules for all phases

- Work on ONE phase at a time, and only on that phase's tasks.
- Do one phase, then stop.
- You do not need to wait for the user's OK on the plan. Ask only if something
  is unclear, risky, or could delete data.
- Create the phase branch named in the plan from the latest `develop`. Make
  small commits, push that branch and open a PR into `develop`.
- Never push to `main` or `develop`, never force push, and never merge a PR.
  The user tests and merges.
- The user does the conflict, revert and cherry-pick exercises. Do not do them.
- Keep the code simple and in the existing style, because the user must explain
  it. Do not add new libraries without asking.
- Check permissions in the backend, not only in the UI.
- Add tests for backend changes. Run the backend tests and the frontend build,
  and fix any failures.
- Do not open or print `.env` files.
- Do not delete databases, Docker volumes or uploaded files without asking.
- If the plan is unclear or does not match the code, ask the user.

## Reviews

The user works alone, so no teammate reviews the PRs. Before opening
the PR for each phase, review the changes and report any bugs or security
problems.

## At the end of each phase

1. Tick the finished tasks in `TaskFlow_Plan.txt`.
2. Explain how to test it by hand, as admin and as employee.
3. Commit the work as small commits and push the phase branch.
4. Open the PR using the plan's template and give the link. If the PR cannot be
   opened, give the compare link, title and description instead.
5. Explain in simple words how it works: table > API route > page.

Then stop and wait for the user.
