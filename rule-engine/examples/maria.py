"""Generate Maria's Fair Notice Receipt for the Ohio job-loss pilot."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from fairnotice import FactPattern, RuleEngine
from fairnotice.rules import ohio_job_loss_ruleset


def main() -> None:
    engine = RuleEngine(ohio_job_loss_ruleset())

    maria = FactPattern(
        jurisdiction="OH",
        life_event="involuntary_job_loss",
        separation_date=date(2026, 6, 15),
        employer_size=450,
        separation_type="involuntary",
        household_size=3,
        monthly_income=0,
        current_health_coverage=True,
        has_401k=True,
        language_preference="es",
    )

    receipt = engine.evaluate(maria)
    receipt_json = receipt.model_dump_json(indent=2)
    print(receipt_json)

    output_path = Path(__file__).with_name("maria_receipt.json")
    output_path.write_text(receipt_json)
    print(f"\nReceipt written to {output_path}", file=__import__("sys").stderr)


if __name__ == "__main__":
    main()
