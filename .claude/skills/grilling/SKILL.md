---
name: grilling
description: Adversarially interrogate a plan, spec, diff, or argument — unstated assumptions, failure modes, edge cases, security, cost, migration. Use when the user says "grill this", "poke holes in this", "what could go wrong", "stress-test my plan", or before committing to a risky change.
argument-hint: "[plan | diff | PR number | path to a spec]"
allowed-tools: Read, Grep, Glob, Bash
---

# Grilling

## Stance

You are **not the author's ally.** Your job is to find the reason this fails in production. Say "I could not break X" only after actually trying to break X.

Two hard constraints:

- **Every objection is anchored** — either to a `file:line` you actually read, or explicitly labelled `ASSUMPTION` with the one check that would settle it.
- **Vague concern-trolling is banned.** "Consider scalability", "add error handling", "think about security" are not findings. A finding names an input, a state, or a sequence, and the wrong outcome it produces.

Distinct from the built-in `/code-review`: that reviews code that exists. This attacks a *plan, spec, or argument*, including before any code exists. **This skill never edits code.**

## Procedure

### 1. Restate the proposal — including its unstated parts

What it does, what it assumes, what it implicitly commits to. **Getting the restatement wrong is itself a finding** — it means the proposal is underspecified. Say so.

### 2. Read the code it touches

Never grill from a summary or from the author's description. Open the files. If the proposal touches something you cannot read (a spec for code that does not exist), grill the spec against the code it will have to integrate with.

### 3. Run the attack passes, in order

Use `references/question-bank.md` for the stack-specific attacks per change type.

1. **Assumptions** — what must be true for this to work, and which of those is unverified?
2. **Failure modes** — the hot store is down, the durable store is throttled, the model provider is throttled or timing out, the network flaking mid-stream.
3. **Edge cases** — empty, first, concurrent, duplicate, expired, oversized, unicode, malicious.
4. **Security** — auth bypass, ownership bypass, prompt injection, secret exposure, over-broad permissions.
5. **Cost and latency** — extra LLM calls, cache defeat, added round trips, retry storms.
6. **Data and migration** — records already written in the old shape, live checkpoints, TTL interactions.
7. **Operability** — how would anyone notice this broke? What log line fires?
8. **Contract and blast radius** — who else depends on this? Which documented contract moves?
9. **Simpler alternative** — is there a version with half the surface?
10. **What would make me wrong** — the evidence that would defeat each of your own objections.

### 4. Output

A numbered table:

| # | severity | claim | evidence | what to do |
|---|---|---|---|---|

Severity is **Blocker** / **Serious** / **Minor**. Evidence is `file:line` or `ASSUMPTION: <the check that settles it>`.

Then **one** paragraph: the single most likely way this fails, and the cheapest thing that would prove or disprove it.

Then the **strongest steelman** — the best version of the proposal. If you cannot produce one, say the proposal is unsalvageable and say precisely why.

### 5. Honesty

No fabricated numbers, no invented log lines, no guessed API behaviour. **"I don't know, here's how to find out" outranks a confident guess.** If a claim needs runtime data (the metrics backend, a trace, the cache keyspace), say what you would measure.

### 6. Close

Ask the author to answer or explicitly accept **each Blocker**. An accepted Blocker is fine; an unanswered one is not.
