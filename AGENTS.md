# Serious Safety

## 1. Repository rules

- **Do not commit directly to main.** Use a separate branch for review.
- Keep the Python implementation in one file until it exceeds 1,000 lines.

## 2. Fuzzy search skills

- [Post-inspection skill layout and implementation](skills/post-inspection/AGENTS.md)
- [Source pages and Markdown templates](skills/post-inspection/templates/AGENTS.md)

## 3. Scaffolding

A scaffold includes the **complete directory and file structure** for the requested plugin or skill. Start from the current layout of the closest released skill and adapt it to the new plan. For fuzzy search skills, use [Post-Inspection](skills/post-inspection/) as the reference.

- Include the manifest when scaffolding a new plugin. Skills in an existing plugin share its manifest.
- Place the implementation plan in `AGENTS.md` beside `SKILL.md`. Put the source-to-template mapping in `templates/AGENTS.md` and create every mapped file, including the contents page.
- Include the project metadata, lockfile, launcher, data, exclusions, schema, CLI, and tests from the reference layout. Use the new skill and command names.
- Keep metadata and configuration valid. Generate `uv.lock` from `pyproject.toml`. Leave the launcher, CLI, tests, and content templates as empty placeholders unless implementation or extraction is requested.
- Check the scaffold against both the reference layout and the plan. Every planned file must be present, including empty placeholders.
