# Skills catalogue

This directory contains 37 operator skills as source Markdown files. Each one
has YAML frontmatter (`name`, `description`) and a procedure with verification
and failure handling. The npm installer turns them into Agent Skills packages
(`<name>/SKILL.md`) for Claude Code and Codex.

| Category | Skills |
| --- | ---: |
| [diagnostics](diagnostics/) | 6 |
| [security](security/) | 10 |
| [containers](containers/) | 3 |
| [network](network/) | 2 |
| [operations](operations/) | 5 |
| [governance](governance/) | 2 |
| [incident-response](incident-response/) | 5 |
| [backup](backup/) | 1 |
| [agents](agents/) | 3 |

Each category README is a file-level catalogue. These README files are
documentation, not agent skills.

Install all skills with:

```bash
npx infrastructure_skills_n_scripts -g
```

Use `--category <name>`, `--skill <name-or-glob>`, or `--list` to inspect the
catalogue first. The [main README](../README.md) covers installation and the
repository map.
