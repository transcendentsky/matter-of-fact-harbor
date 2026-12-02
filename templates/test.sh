#!/bin/bash
set -uo pipefail
LOGS=/logs/verifier
mkdir -p "$LOGS"
rm -f "$LOGS/score.json" "$LOGS/reward.json" "$LOGS/reward.txt" "$LOGS/score-stdout.txt"
python3 /tests/verify.py --answer /app/answer.txt --reference /tests/reference.json \
  --output "$LOGS/score.json" > "$LOGS/score-stdout.txt" 2>&1
rc=$?
echo "verify.py exit status: $rc"
if [ -s "$LOGS/score.json" ]; then
  python3 - "$LOGS" <<'PY'
import json
import sys
from pathlib import Path
logs = Path(sys.argv[1])
report = json.loads((logs / "score.json").read_text(encoding="utf-8"))
reward = float(report["reward"])
reward = max(0.0, min(1.0, reward))
(logs / "reward.json").write_text(json.dumps({"reward": reward, "normalized_score": reward}) + "\n", encoding="utf-8")
(logs / "reward.txt").write_text(str(reward))
print(json.dumps({"reward": reward, "normalized_score": reward}))
PY
else
  echo "no usable score.json; the verifier produced no reward" >&2
  exit 1
fi
exit 0
