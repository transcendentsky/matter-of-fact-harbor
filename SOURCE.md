# Source data and attribution

- Upstream repository: <https://github.com/cognitiveailab/matter-of-fact>
- Pinned commit: `a012d8182fbf25434c4389102e81ad282528a100`
- Paper: Matter-of-Fact, EMNLP 2025 (see the upstream README for the citation and
  licence).

`prepare.py` downloads these files from
`https://raw.githubusercontent.com/cognitiveailab/matter-of-fact/<commit>/`:

| file | role | claims |
|---|---|---:|
| `benchmark/matteroffact.train.2022.1376.json` | official 2022 train | 1,376 |
| `benchmark/matteroffact.validation.2023.2538.json` | official 2023 validation | 2,538 |
| `benchmark/matteroffact.test.20242025.4446.json` | official 2024–2025 test | 4,446 |
| `models/20-shot-prompt.trainingset.json` | official 20-shot prompt examples | 20 |

The four files are verified for counts, balanced labels and 20 examples before
any task is generated. The upstream dataset and prompt remain under the upstream
licence; this repository only adds the fixed balanced subsets, task generation
and the label-comparison verifier. No upstream file is committed here (download
them with `prepare.py`); generated tasks and gold labels stay private.
