# Matter-of-Fact Harbor tasks (1,000 Train / 1,000 Test)

This repository prepares the [Matter-of-Fact](https://github.com/cognitiveailab/matter-of-fact)
(EMNLP 2025) scientific-claim benchmark as Harbor tasks. It is the data
repository for the `matter-of-fact` Benchmark package in
[Prism-Shadow/penguin-harness-benchmark](https://github.com/Prism-Shadow/penguin-harness-benchmark).

- Upstream: `cognitiveailab/matter-of-fact` at commit
  `a012d8182fbf25434c4389102e81ad282528a100`.
- Official temporal splits: train 2022 (1,376 claims), validation 2023 (2,538),
  test 2024–2025 (4,446; 2,223 true / 2,223 false). All three are balanced.
- This repository fixes a **community subset**: 1,000 Train (500/500 from the
  official 2022 train) and 1,000 Test (500/500 from the official 2024–2025
  test), seed 42. A 1,000-claim Validation subset (500/500 from official 2023,
  seed 43) is provided for optional model selection. The exact **neutral task
  ids** are in `splits/`; the official labels are fetched and verified by
  `prepare.py`.
- Public task ids are `mof-` plus 12 hex characters of the SHA-256 of the
  official claim id. The official claim id ends in `_T` or `_F`, which encodes
  the gold label; it is never written into a public split, task directory or
  task config. The official claim id and label stay in the generated
  `tests/reference.json`, which must remain private.
- The `matter-of-fact` Benchmark package uses the fixed 1,000-claim Test subset;
  the Train and optional Validation subsets remain available for development
  and model selection.
- Each task asks for one claim. The solver reads the official 20-shot prompt and
  writes one JSON answer to `/app/answer.txt`; the verifier compares the parsed
  `claim_true_or_false` with the official gold label. Reward = 1 (match) or
  0 (mismatch or unparseable); generated tasks contain the gold labels and must
  stay private.

## Repository layout

```text
prepare.py                 download → verify → generate Harbor tasks
splits/train.json          fixed 1,000 balanced 2022-train subset (seed 42)
splits/test.json           fixed 1,000 balanced 2024-2025-test subset (seed 42)
splits/validation.json     optional 1,000 balanced 2023-validation subset (seed 43)
templates/                 instruction, Dockerfile, verifier, test.sh
job.yaml                   example Harbor job for the integrated 1,000-claim Test subset
job-train.yaml             example Harbor job for Train
job-test.yaml              example Harbor job for Test
job-validation.yaml        example Harbor job for the optional Validation subset
PROTOCOL.md                split, trial, metric and reporting rules
SOURCE.md                  upstream files, commit and licence pointer
LICENSE                    Apache-2.0 for this repository's original code
```

`.gitignore` excludes `vendor/` (downloaded official data), `generated/` (tasks
with gold labels), `jobs/` and `__pycache__/`.

## Prepare locally

Requirements: Python 3.11+ (stdlib only), Docker with Compose v2, `uv`, `tar`,
and network access to GitHub/raw.githubusercontent.com, Docker Hub and the
Debian/PyPI mirrors used by the agent image.

```bash
python3 prepare.py
```

`prepare.py`:

1. downloads the four official files from raw.githubusercontent.com at the pinned
   commit into `vendor/data/` (train, validation, test, 20-shot prompt) and
   verifies the claim counts, balance and 20-shot count;
2. maps every public task id to the matching official claim and verifies that
   the selected labels match the declared 500/500 balance in `splits/`;
3. generates one Harbor task per selected claim under
   `generated/train/tasks/<task-id>/` and `generated/test/tasks/<task-id>/`;
4. leaves the generated tasks (with the official claim id and gold label in
   `tests/reference.json`) private.

Options: `--split train,test,validation` to include the optional validation
tasks; `--limit N` for a debug generation; `--data-dir` to reuse an existing
official data directory; `--force` to regenerate; `--out` to choose another
output root.

The Dockerfile is `python:3.12-slim`; no benchmark image needs to be built.

## Run a task or a split

Prepare the shared Harbor adapter once from the Benchmark repository's `main`
branch and follow its [shared run instructions](https://github.com/Prism-Shadow/penguin-harness-benchmark/blob/main/README.md#running-a-task-for-agents):

```bash
git clone --branch main --depth 1 --filter=blob:none --sparse \
  https://github.com/Prism-Shadow/penguin-harness-benchmark.git penguin-benchmark-adapter
git -C penguin-benchmark-adapter sparse-checkout set agents
export ADAPTER_DIR="$(git -C penguin-benchmark-adapter rev-parse --show-toplevel)/agents"
git -C "$ADAPTER_DIR" rev-parse HEAD
```

One trial of one generated task (run from this checkout):

```bash
export PYTHONPATH="$ADAPTER_DIR"
uvx --from harbor==0.23.0 harbor run -p generated/test/tasks -i <task-id> \
  -a penguin_agent:PenguinAgent -m <provider>/<model_id> \
  --ak thinking=<level> --ak penguin_version=<penguin version> \
  --ak run_timeout=5m --ak max_turns=10 \
  --extra-docker-compose "$ADAPTER_DIR/shared-network.yaml" \
  --agent-setup-timeout-multiplier 2.5 -k 1 -n 1 \
  --job-name <job name> -o jobs -y
```

The shared-network overlay is optional but recommended for these single-container
public tasks (it avoids exhausting Docker address pools; create the network once
with `docker network create --subnet 10.233.0.0/16 penguin-bench`). Never add it
to a task whose agent phase is not public.

For a whole split, edit the placeholder `model_name` in `job-train.yaml` /
`job-test.yaml` (and the thinking level/versions if needed), then:

```bash
export PYTHONPATH="$ADAPTER_DIR"
uvx --from harbor==0.23.0 harbor run -c job-test.yaml \
  --extra-docker-compose "$ADAPTER_DIR/shared-network.yaml" -y
```

## Evaluation protocol

See [PROTOCOL.md](PROTOCOL.md) for the full rules. In short:

- Train (1,000) is for optimization/iteration; Test (1,000) is held out. Use the
  optional Validation (1,000) for model selection if needed. Never select a
  version on Test.
- One independent trial per claim; one attempt; `run_timeout=5m`,
  `max_turns=10`; 20-shot official prompt; record the model, thinking level,
  adapter commit, tools/network access and PenguinHarness version.
- Score = 100 × verifier reward. Report accuracy (correct/attempted), valid
  labels, unparseable answers and execution failures separately; a completed
  solver with no/invalid answer is a 0, while a trial where the agent never ran
  has no score.
- The official benchmark is a temporally split claim-verification task. Test
  claims are from 2024–2025 papers; models may have seen them. These are not the
  paper's temporally filtered retrieval baselines; record tools/network and do
  not mix no-retrieval and retrieval results.

## Attribution and privacy

The claims, labels, splits and 20-shot prompt belong to
[cognitiveailab/matter-of-fact](https://github.com/cognitiveailab/matter-of-fact)
(EMNLP 2025); see [SOURCE.md](SOURCE.md) for the upstream terms and [LICENSE](LICENSE)
for this repository's original code. Generated tasks contain the official claim
id and gold label in `tests/reference.json`; keep `generated/`, `vendor/`,
`jobs/` and raw traces private and never give the solver the `tests/` directory.
The public content of this repository is `prepare.py`, `templates/`, `splits/`,
the job templates and the documents.
