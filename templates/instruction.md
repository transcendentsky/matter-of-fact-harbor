Read `/app/task.md`. It contains one Matter-of-Fact scientific claim and the
official 20-shot examples.

Decide whether the claim is more likely **true/feasible** or
**false/infeasible**, and write your final answer to `/app/answer.txt` as one
JSON object:

```json
{"claim_true_or_false": true, "explanation": "..."}
```

Use `true` or `false` (not a string) for `claim_true_or_false`. The benchmark
reads only that label from `/app/answer.txt`; anything else you write there is
ignored.
