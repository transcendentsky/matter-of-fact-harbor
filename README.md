# Matter-of-Fact Harbor tasks (official 2022 Train / 2023 Validation / 2024–2025 Test)

This repository prepares the [Matter-of-Fact](https://github.com/cognitiveailab/matter-of-fact)
(EMNLP 2025) scientific-claim benchmark as Harbor tasks. It is the data
repository for the `matter-of-fact-train`, `matter-of-fact-validation` and
`matter-of-fact-test` Benchmark packages in
[Prism-Shadow/penguin-harness-benchmark](https://github.com/Prism-Shadow/penguin-harness-benchmark).

- Upstream: `cognitiveailab/matter-of-fact` at commit
  `a012d8182fbf25434c4389102e81ad282528a100`.
- Official temporal splits, used in full:
  - Train 2022: 1,376 claims (688 true / 688 false);
  - Validation 2023: 2,538 claims (1,269 true / 1,269 false);
  - Test 2024–2025: 4,446 claims (2,223 true / 2,223 false).
  All three are balanced.
- The exact **neutral task ids** are in `splits/`; the official labels are
  fetched and verified by `prepare.py`. There is no sampled subset and no
  community seed: these are the official temporal splits.
- Public task ids are `mof-` plus 12 hex characters of the SHA-256 of the
  official claim id. The official claim id ends in `_T` or `_F`, which encodes
  the gold label; it is never written into a public split, task directory or
  task config. The official claim id and label stay in the generated
  `tests/reference.json`, which must remain private.
- Each task asks for one claim. The solver reads the official 20-shot prompt and
  writes one JSON answer to `/app/answer.txt`; the verifier compares the parsed
  `claim_true_or_false` with the official gold label. Reward = 1 (match) or
  0 (mismatch or unparseable); generated tasks contain the gold labels and must
  stay private.

## Repository layout

```text
prepare.py                 verify → generate Harbor tasks
data/                      official train/validation/test JSON and 20-shot prompt
splits/train.json          official 2022 train split (1,376 task ids)
splits/validation.json     official 2023 validation split (2,538 task ids)
splits/test.json           official 2024-2025 test split (4,446 task ids)
templates/                 instruction, Dockerfile, verifier, test.sh
job.yaml                   example Harbor job for the full Test split
job-train.yaml             example Harbor job for Train
job-validation.yaml        example Harbor job for Validation
job-test.yaml              example Harbor job for Test
PROTOCOL.md                split, trial, metric and reporting rules
SOURCE.md                  upstream files, commit and licence pointer
LICENSE                    Apache-2.0 for this repository's original code
```

`.gitignore` excludes `vendor/` (downloaded official data), `generated/` (tasks
with gold labels), `jobs/` and `__pycache__/`.

## Prepare locally

Requirements: Python 3.11+ (stdlib only), Docker with Compose v2, `uv`, `tar`,
and network access to GitHub (for the shared adapter), Docker Hub and the
Debian/PyPI mirrors used by the agent image. The four official data files are
committed under `data/`; network access to raw.githubusercontent.com is only a
fallback for a missing file.

```bash
python3 prepare.py
```

`prepare.py`:

1. verifies the four official files committed under `data/` (train, validation,
   test and the 20-shot prompt) against their SHA-256, claim counts, balance and
   20-shot count; a missing file is fetched from the pinned commit;
2. maps every public task id to the matching official claim and verifies the
   official split counts and label balance in `splits/`;
3. generates one Harbor task per official claim under
   `generated/train/tasks/<task-id>/`, `generated/validation/tasks/<task-id>/`
   and `generated/test/tasks/<task-id>/`;
4. leaves the generated tasks (with the official claim id and gold label in
   `tests/reference.json`) private.

Options: `--split train,validation,test` selects the splits to generate (the
default is all three); `--limit N` for a debug generation; `--data-dir` to reuse
an existing official data directory; `--force` to regenerate; `--out` to choose
another output root.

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

- Train (1,376) is for optimization/iteration; Validation (2,538) is for
  model/version selection; Test (4,446) is held out. Never select a version on
  Test.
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
