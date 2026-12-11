---
name: storybook-11-write-stories
description: Write Storybook stories for component states and interactions. Use when creating or changing UI components, adding story coverage, or authoring requested Storybook examples in Storybook 11 projects.
---

# Storybook 11 Write Stories

## Applicability gate

- Identify the package root and verify installed Storybook 11+ with a supported project framework.
- If a prerequisite is missing, report the exact gate and request explicit approval before setup, install, upgrade, automigration, addon, or dependency changes.
- Keep repository skill registration separate from installing Storybook or changing project configuration.

## Workflow

1. From the package root, run `npx storybook skills write-stories` by itself; read and follow the instructions it prints for the installed version.
2. Inspect nearby components and stories; follow the project's existing CSF version, naming, imports, and test conventions.
3. Add a story for each reachable, meaningful component state, including relevant variants, loading, empty, error, and disabled states.
4. Add a play function for interactive behavior; assert the visible outcome with realistic props.
5. Use existing Storybook MSW configuration for network mocks. Keep stories independent of live network services; when render-time fetching lacks an established mock, record that state coverage as gated on approved MSW setup.
6. Use project-supported module mocks for other dependencies, and preserve existing stories while adding coverage.
7. Report authored story files and state coverage.

## Sources

- [Storybook 11 write-stories](https://storybook.js.org/docs/11/ai/skills/write-stories)
- [Connect your agent](https://storybook.js.org/docs/11/ai/connect)
