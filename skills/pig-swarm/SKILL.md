---
name: pig-swarm
description: "Trigger: pig-swarm, /pig-swarm, parallel checks, candidate race, fan out. Opt-in read-only fan-out and candidate races; parallel writers follow the ODD Writer trigger."
license: MIT
metadata:
  author: pig-stack
  version: "2.0"
  layer: "3"
disable-model-invocation: true
---

## Activation Contract

Load only when the user invokes `/pig-swarm` or explicitly asks for parallel read-only checks or a race between candidate solutions.

## Hard Rules

- Parallel writers are not this skill's contract. When the user asks to fan out code units, follow the Writer trigger and Parallel writers rules in `skills/pig-mode/references/odd-protocol.md` section 3.
- Read-only workers never edit the workspace. Race candidates each work in their own worktree or `mktemp -d` copy.
- Workers use `inherit-parent` unless `.pig-stack/models.md` sets `pig-swarm workers`.
- Respawn a worker at most once, only when its result lacks the evidence its brief required. A second miss is a recorded gap, never a pass.

## Decision Gates

| Shape | Setup |
|---|---|
| Read-only checks across slices | N read-only workers, each returning `PASS`, `ISSUES`, or `BLOCKED` with evidence. |
| Race between candidate solutions | N isolated candidates and one selection rule: `first-pass`, `rank-all`, or `best-of`. |
| Code units to write in parallel | Follow odd-protocol section 3. Not this skill. |

## Execution Steps

1. Write the done predicate, the slices or candidates, and for races the selection rule.
2. Collect exact `SKILL.md` paths per slice with `skill-registry`.
3. Launch all workers in one batch with standalone briefs (scope, skills, evidence required, verification commands).
4. Apply the selection rule or merge the read-only verdicts. Remove losing candidate worktrees.

## Output Contract

Return: a table of `Slice | Status | Evidence | Gaps`, the race winner and rule when racing, dropouts, and cleanup confirmation.
