import json
from datetime import datetime, timezone
from pathlib import Path

from transactions.schema import Transaction


class RunPersistor:
    def __init__(self, runs_dir: Path):
        self.runs_dir = runs_dir

    def write(
        self,
        *,
        transactions: list[Transaction],
        started_at: datetime,
        ended_at: datetime,
        command: str,
        inputs: dict,
        apps_used: list[str],
        errors: list[dict],
    ) -> Path:
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        filename = ended_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ.json")
        path = self.runs_dir / filename
        payload = {
            "run": {
                "started_at": started_at.astimezone(timezone.utc).isoformat(),
                "ended_at": ended_at.astimezone(timezone.utc).isoformat(),
                "command": command,
                "inputs": inputs,
                "apps_used": apps_used,
                "errors": errors,
            },
            "transactions": [t.to_dict() for t in transactions],
        }
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return path
