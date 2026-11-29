---
name: reframe
description: "Trigger: reframe, /reframe, expert words, what is this called. Teaches the expert terms for what the user is building, borrows from neighboring fields, and rewrites the description with them."
license: MIT
metadata:
  author: pig-stack
  version: "1.0"
  layer: "6"
disable-model-invocation: true
---

## Activation Contract

Load only when the user invokes `/reframe` or asks for the expert vocabulary behind what they are building.

## Hard Rules

- Teach and rewrite only. Never run the task, edit files, or spawn workers.
- Start from the user's own files, code, and description, not a summary.
- Open every link and confirm it uses the term that way. Cut any citation you cannot confirm.
- No padding.

## Decision Gates

| Description | Action |
|---|---|
| Could name more than one problem | First list the two or three problems it could be, each with the one term that names it and the sign that tells it apart. Teach the most likely one and say why you picked it. |
| Names one problem | Go straight to the terms. |

## Execution Steps

1. Give 8 to 12 terms, ranked by how much each would change what gets built. For each: the word, its meaning in one plain sentence, the part of the description it names, one real project, paper, or system that uses it that way with a link, and what it lets the user ask an agent for.
2. Pick 2 or 3 neighboring fields that solved the same shape of problem under other names. For each: what carries over, where the analogy breaks, and which terms come back.
3. Name what the user did not mention but should care about.
4. Rewrite the description with the new words.

## Output Contract

Return the ranked terms, the neighboring fields, the missing concerns, then the rewritten description in one code block.
