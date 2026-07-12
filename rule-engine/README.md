# FairNotice Rule Engine (Pilot)

Deterministic rule engine and receipt model for the Ohio involuntary job-loss pilot.

## Quick start

```bash
cd rule-engine
python -m venv ../.venv
source ../.venv/bin/activate
pip install -e ".[dev]"
```

## Run tests

```bash
python -m pytest -v
```

## Generate Maria's sample receipt

```bash
python examples/maria.py
```

This writes `examples/maria_receipt.json`.

## Design notes

- The rule engine is deterministic: every conclusion traces through a rule to identifiable legal authority.
- LLMs are never used to generate legal conclusions; they may only be introduced later for explanation/translation layers.
- Rules are versioned and reference specific legal-version pins.
- Receipts expose all 11 required elements from the product brief.
