---
name: skill-registry
description: "Trigger: skill-registry, update skills, refresh registry, skill resolver. Indexes available SKILL.md files and injects exact paths before subagent delegation."
license: MIT
metadata:
  author: pig-stack
  version: "1.0"
  layer: "5"
---

## Activation Contract

Load after creating, moving, or updating skills, or when resolving exact `SKILL.md` paths prior to spawning subagents.

## Hard Rules

- **Index only, never summarize:** Registries store `name`, `Trigger / description`, `scope`, and exact `path`. Subagents read the full `SKILL.md` so intent never degrades.
- **Two sources:** pig-stack skills come from `skills/REGISTRY.md`, with paths resolved against the pig-stack root. Project skills come from the project's `.atl/skill-registry.md` when present. Never write pig-stack paths into the project registry.
- **Absolute paths in briefs:** Resolve every path to an absolute path before passing it to a subagent.
- **Cap injected paths:** Pass at most 5 matching `SKILL.md` paths per subagent launch under `## Skills to load before work`, prioritizing file/code context over general workflow skills.
- **Self-correct on fallback:** If a subagent returns `skill_resolution` other than `paths-injected`, re-resolve the paths from both sources before the next delegation.

## Decision Gates

| Situation | Action |
|---|---|
| Editing pig-stack itself | Run `python3 scripts/generate_registry.py` to refresh `skills/REGISTRY.md`. |
| Project has no `.atl/skill-registry.md` | Scan `./skills`, `.agents/skills`, `.cursor/skills`, `.claude/skills` read-only and select exact paths. |
| Same skill name exists in project and globally | Project skill overrides global skill. |

## Execution Steps

1. Read `skills/REGISTRY.md` and the project registry, or scan when the project has none.
2. Match the delegated task's file extensions and actions against the `Trigger` column (max 5 skills).
3. Inject absolute paths in the subagent brief under `## Skills to load before work`.

## Output Contract

Return: registry path, indexed skill count, and exact `SKILL.md` paths selected for delegation (if delegating).
