---
name: storybook-11-component-docs
description: Discover documented Storybook components, props, and usage examples before UI changes. Use for component selection, API questions, and reuse planning in Storybook 11 projects.
---

# Storybook 11 Component Docs

## Applicability gate

- Identify the package root and verify installed Storybook 11+ plus a components manifest supported by the project's framework.
- If a prerequisite is missing, report the exact gate and request explicit approval before setup, install, upgrade, automigration, addon, or dependency changes.
- Keep repository skill registration separate from installing Storybook or changing project configuration.

## Workflow

1. From the package root, run `npx storybook skills component-docs` by itself; read and follow the instructions it prints for the installed version.
2. Discover available components with `npx storybook tools docs list`.
3. Read the selected component docs with `npx storybook tools docs show --id "<component-id>"`.
4. Compare documented summaries, props, accessibility properties, and example stories before recommending reuse.
5. Read source files only when Storybook documentation leaves a decision-relevant detail open; label any undocumented behavior as an evidence gap.
6. Cite component IDs and the documented props that support the recommendation.

Use composed Storybooks when their components manifest is available. Answer from documented APIs and preserve the project's component conventions.

## Sources

- [Storybook 11 component-docs](https://storybook.js.org/docs/11/ai/skills/component-docs)
- [Connect your agent](https://storybook.js.org/docs/11/ai/connect)
