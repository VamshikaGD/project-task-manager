# TaskFlow - working rules

`TaskFlow_Plan.txt` is the source of truth for this project. Read it, and
`README.md`, before starting any phase.

## Rules for all phases

- Work on ONE phase at a time, and only on that phase's tasks.
- Before coding, show a short plan with the files that will change, and wait
  for the user's OK.
- Check that the user is on the correct branch from the plan. If not, give the
  command to create it from the latest `develop`.
- Keep the code simple and in the existing style, because the user must explain
  it. Do not add new libraries without asking.
- Check permissions in the backend, not only in the UI.
- Add tests for backend changes. Run the backend tests and the frontend build,
  and fix any failures.
- Do not commit, push or merge. Do not open or print `.env` files.
- Do not delete databases, Docker volumes or uploaded files without asking.
- If the plan is unclear or does not match the code, ask the user.

## Reviews

The user works alone, so no teammate reviews the PRs. Before the user commits
each phase, review the changes and report any bugs or security problems.

## At the end of each phase

1. Tick the finished tasks in `TaskFlow_Plan.txt`.
2. Explain how to test it by hand, as admin and as employee.
3. Give the `git add` and `git commit` commands, as small commits.
4. Write the PR title and description using the plan's template.
5. Explain in simple words how it works: table > API route > page.

Then stop and wait for the user.
