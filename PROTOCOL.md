# Matter-of-Fact evaluation protocol

This file defines the split and experimental settings for the
`matter-of-fact-train`, `matter-of-fact-validation` and `matter-of-fact-test`
Benchmark packages. It follows the package/job conventions of the
`penguin-harness-benchmark` repository.

## Official temporal split

Matter-of-Fact is temporally split; this repository uses all three official
splits in full:

| role | official split | claims | source |
|---|---|---:|---|
| Train | 2022 | 1,376 | `matteroffact.train.2022.1376.json` |
| Validation | 2023 | 2,538 | `matteroffact.validation.2023.2538.json` |
| Test | 2024–2025 | 4,446 | `matteroffact.test.20242025.4446.json` |

All three official splits are balanced (Train 688/688, Validation 1,269/1,269,
Test 2,223/2,223). There is no sampled subset and no community seed.

The exact neutral task ids are committed in `splits/`; `prepare.py` maps them to
the official claims, fetches the official labels and verifies the full official
counts and balance at the pinned commit. The official claim ids end in `_T`/`_F`
and therefore stay private with the labels in the generated
`tests/reference.json`.

Use Train for iteration, Validation only for model/version selection, and Test
for held-out evaluation. Never choose a candidate on Test.

## Prompt and trial settings

- The official 20-shot prompt, built exactly as the upstream
  `main_llm_baseline.py` / `run_smoke.py` `build_prompt` (20 training examples
  plus the claim and output-format instructions). No retrieval is added by the
  prompt.
- One independent trial per claim; one attempt in the default job.
- Defaults: `run_timeout=5m`, `max_turns=10`, thinking `high`, one concurrent
  group of four trials, HTTP model API over public network. Adjust as needed and
  record every change.
- The solver writes one JSON object to `/app/answer.txt`:
  `{"claim_true_or_false": true|false, "explanation": "..."}`. The verifier
  reads only the label.
- Record the adapter commit, PenguinHarness version, model pair, thinking level,
  budgets, allowed tools and network access. Use identical settings between the
  Train, Validation and Test arms.
- The official benchmark is a knowledge/verification task with 2024–2025 test
  papers; a model may have seen them. If tools/retrieval are enabled, say so and
  do not compare those results with no-retrieval runs. These are not the paper's
  temporally filtered RAG baselines.

## Metrics and failures

- Score one claim as `100 × verifier reward`: 1 if the parsed
  `claim_true_or_false` equals the official gold label, otherwise 0.
- Report accuracy = correct / attempted, with the denominator; separately report
  unparseable/missing answers, execution failures and grading failures.
- A completed solver with no or invalid answer receives 0. A trial whose agent
  never ran (`server_failed`, `config_failed`, requests=0, no
  `agent_execution.started_at`) has no score; record it separately and do not
  count it as 0.
- Retry only a trial whose agent never ran, with a new job name and a stated
  repair; never rerun a trial after the agent ran.
- Report the full official split (Train 1,376 / Validation 2,538 / Test 4,446)
  and the exact commit. These are the official claims, but scores still use this
  repository's prompt and label-comparison verifier, not the paper's official
  leaderboard.

## Privacy

Generated tasks carry the official claim id and gold label in
`tests/reference.json`. Keep `generated/`, `vendor/`, `jobs/` and raw solver
traces private; the solver must
never see the `tests/` directory or the gold label. Never commit credentials or
put an API key on a command line.
