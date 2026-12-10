---
name: storybook-11-ui-review
description: Create a curated Storybook review of changed UI and affected stories. Use when a user requests a visual review or an authorized UI workflow calls for a review in Storybook 11.
---

# Storybook 11 UI Review

## Applicability gate

- Identify the package root and verify installed Storybook 11 plus an agent connection through repository skills or the Storybook MCP server.
- Confirm a running Storybook dev server; reuse the project's existing server.
- If a prerequisite is missing, report the exact gate and request explicit approval before setup, install, upgrade, automigration, addon, or dependency changes.
- Keep repository skill registration separate from installing Storybook or changing project configuration.

## Workflow

1. From the package root, run `npx storybook skills ui-review` by itself; read and follow the instructions it prints for the installed version.
2. Build the review when requested, or when an authorized project workflow explicitly directs review creation.
3. Select the stories affected by the change and arrange two to five groups from changed components through the pages that use them.
4. Include every story created for the change; label the selection as curated rather than exhaustive.
5. Use the running server. Start one server from the project's documented script only when the review is authorized and none is active; leave it running for continued inspection.
6. Link the review and summarize its changed components, story groups, and evidence. For changes with zero visible UI delta, report that review output is inapplicable.

## Sources

- [Storybook 11 UI review](https://storybook.js.org/docs/11/ai/skills/ui-review)
- [Connect your agent](https://storybook.js.org/docs/11/ai/connect)
