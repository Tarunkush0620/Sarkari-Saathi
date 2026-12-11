"""Export verified dataset, evaluation metrics, and figures for the TypeScript UI."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from app import load_records


def main() -> None:
    records, _, eval_summary = load_records()

    web_data_dir = Path("web/src/data")
    web_data_dir.mkdir(parents=True, exist_ok=True)
    web_fig_dir = Path("web/public/figures")
    web_fig_dir.mkdir(parents=True, exist_ok=True)

    (web_data_dir / "schemes.json").write_text(
        json.dumps(records, ensure_ascii=False), encoding="utf-8"
    )

    track_b = json.loads(Path("reports/eval/track_b_evaluation.json").read_text(encoding="utf-8"))
    downstream = json.loads(Path("reports/eval/downstream_eval.json").read_text(encoding="utf-8"))
    eval_payload = {
        "track_a": eval_summary,
        "track_b": track_b,
        "downstream": downstream,
    }
    (web_data_dir / "eval.json").write_text(
        json.dumps(eval_payload, ensure_ascii=False), encoding="utf-8"
    )

    for png in Path("reports/figures").glob("*.png"):
        shutil.copy2(png, web_fig_dir / png.name)

    print(f"Exported {len(records)} schemes + eval bundle to {web_data_dir}")


if __name__ == "__main__":
    main()
