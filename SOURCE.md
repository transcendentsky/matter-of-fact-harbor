# Source data and attribution

- Upstream repository: <https://github.com/cognitiveailab/matter-of-fact>
- Pinned commit: `a012d8182fbf25434c4389102e81ad282528a100`
- Paper: Matter-of-Fact, EMNLP 2025 (see the upstream README for the citation and
  licence).

The four official files are committed under `data/` and are also available from
`https://raw.githubusercontent.com/cognitiveailab/matter-of-fact/<commit>/`:

| local file | upstream path | role | claims | SHA-256 |
|---|---|---|---:|---|
| `data/matteroffact.train.2022.1376.json` | `benchmark/matteroffact.train.2022.1376.json` | official 2022 train | 1,376 | `4302a25d0924a1451c973c841864c7d6ad0b8678b8af93028633e332dd489969` |
| `data/matteroffact.validation.2023.2538.json` | `benchmark/matteroffact.validation.2023.2538.json` | official 2023 validation | 2,538 | `3f70d24dd58cc0a5a45951c39cdaeb480ebd45a8fa1d8e91fb1628c6fa4de791` |
| `data/matteroffact.test.20242025.4446.json` | `benchmark/matteroffact.test.20242025.4446.json` | official 2024–2025 test | 4,446 | `33e48613e4722b5f951eec195609eb00530a7629637f2eba7644a8d7dd7bca91` |
| `data/20-shot-prompt.trainingset.json` | `models/20-shot-prompt.trainingset.json` | official 20-shot prompt examples | 20 | `07c03d5aa4a1cc0863312e4e0c53e41ea5326b1a20a8e3bb44fc9b15d89230d9` |

`prepare.py` verifies the SHA-256, counts, balanced labels and 20 examples before
any task is generated. The upstream dataset and prompt remain under the upstream
terms; this repository only adds the neutral task ids, the full official split
manifests, task generation and the label-comparison verifier. Generated tasks
contain the official claim ids and gold labels and stay private.
No separate upstream licence file or licence metadata was present in the upstream
repository at the pinned commit; consult the upstream project for its terms.

The original adapter code and documentation in this repository (for example
`prepare.py`, `templates/`, the job templates and `PROTOCOL.md`) are licensed
under the Apache License 2.0; see `LICENSE`.
