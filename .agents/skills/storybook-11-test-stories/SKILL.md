---
name: storybook-11-test-stories
description: Run and interpret Storybook story tests and accessibility checks. Use when validating changed stories, targeted story files, or a Storybook 11 suite.
---

# Storybook 11 Test Stories

## Applicability gate

- Identify the package root and verify installed Storybook 11+.
- Verify the Vitest addon and Vite builder before running the Storybook story-test command; verify the accessibility addon before expecting accessibility checks.
- If a prerequisite is missing, report the exact gate and request explicit approval before setup, install, upgrade, automigration, addon, or dependency changes.
- Keep repository skill registration separate from installing Storybook or changing project configuration.

## Workflow

1. From the package root, run `npx storybook skills test-stories` by itself; read and follow the instructions it prints for the installed version.
2. Test changed stories with `npx storybook tools test run --changed`, selected files with `npx storybook tools test run <story-files...>`, or the full suite with `npx storybook tools test run`.
3. Record the exact command, test outcome, and failing story details.
4. Fix accessibility findings introduced by the change; report pre-existing findings separately.
5. Keep the configured accessibility test level unchanged. Request approval before visual design changes made to address findings such as color contrast.
6. Report unavailable checks when their documented addon or builder prerequisite is absent.

## Sources

- [Storybook 11 test-stories](https://storybook.js.org/docs/11/ai/skills/test-stories)
- [Connect your agent](https://storybook.js.org/docs/11/ai/connect)
