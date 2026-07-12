"""Deterministic rule engine for FairNotice."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from .models import (
    ChallengeRoute,
    FactPattern,
    HumanEscalation,
    NoApplicableRuleError,
    Receipt,
    ReceiptElements,
    RuleOutput,
    RuleSet,
)


class RuleEngine:
    """Evaluate versioned rules against a fact pattern to produce a receipt."""

    DEFAULT_RECEIPT_VERSION = "1.0.0"
    DEFAULT_VALIDITY_DAYS = 180

    def __init__(self, ruleset: RuleSet) -> None:
        self.ruleset = ruleset

    def evaluate(self, facts: FactPattern) -> Receipt:
        """Run every rule in the ruleset and assemble a Fair Notice Receipt."""
        if facts.jurisdiction != self.ruleset.jurisdiction:
            raise NoApplicableRuleError(
                f"Ruleset jurisdiction {self.ruleset.jurisdiction} does not match "
                f"facts jurisdiction {facts.jurisdiction}"
            )
        if facts.life_event != self.ruleset.life_event:
            raise NoApplicableRuleError(
                f"Ruleset life_event {self.ruleset.life_event} does not match "
                f"facts life_event {facts.life_event}"
            )

        outputs: list[RuleOutput] = []
        for rule in self.ruleset.rules:
            if rule.applies(facts):
                output = rule.apply(facts)
                output.category = rule.category
                outputs.append(output)

        if not outputs:
            raise NoApplicableRuleError(
                f"No rules apply for {facts.life_event} in {facts.jurisdiction}"
            )

        return self._assemble_receipt(facts, outputs)

    def _assemble_receipt(
        self, facts: FactPattern, outputs: list[RuleOutput]
    ) -> Receipt:
        now = datetime.now(timezone.utc)
        expiration = now + timedelta(days=self.DEFAULT_VALIDITY_DAYS)

        # Aggregate next actions, consequences, and sources.
        next_actions = []
        consequences = []
        sources = []
        answers = []
        lowest_authority = "binding_statute"  # start most authoritative
        authority_rank = {
            "binding_statute": 0,
            "binding_regulation": 1,
            "agency_guidance": 2,
            "interpretation": 3,
            "prediction": 4,
            "unresolved": 5,
        }

        for out in outputs:
            answers.append(f"**{out.category}**: {out.answer}")
            next_actions.extend(out.next_actions)
            consequences.extend(out.consequences)
            sources.extend(out.sources)
            if authority_rank.get(out.authority_status.value, 99) > authority_rank.get(
                lowest_authority, 99
            ):
                lowest_authority = out.authority_status.value

        # Deduplicate sources preserving order.
        seen = set()
        unique_sources = []
        for src in sources:
            key = src.citation
            if key not in seen:
                seen.add(key)
                unique_sources.append(src)

        # Aggregate reliance status: protected only if every output is protected.
        protected = all(out.reliance_status.protected for out in outputs)
        remedies = list(
            dict.fromkeys(
                remedy
                for out in outputs
                for remedy in (out.reliance_status.remedies or [])
            )
        )
        conditions = list(
            dict.fromkeys(
                condition
                for out in outputs
                for condition in (out.reliance_status.conditions or [])
            )
        )

        if protected:
            reliance_explanation = (
                "You may rely on this answer for penalty and deadline purposes. "
                "If this answer is materially incorrect and you reasonably followed it, "
                "you will receive a correction period and will not be assessed penalties."
            )
        else:
            reliance_explanation = (
                "This answer includes conclusions that are guidance or predictions. "
                "Only the binding-law portions carry reliance protection."
            )

        elements = ReceiptElements(
            answer="\n\n".join(answers),
            next_actions=next_actions,
            consequences=consequences,
            sources=unique_sources,
            authority_status=lowest_authority,
            reliance_status={
                "protected": protected,
                "remedies": remedies,
                "conditions": conditions,
                "explanation": reliance_explanation,
            },
            human_escalation=HumanEscalation(
                available=True,
                route="live_chat",
            ),
            challenge_route=ChallengeRoute(
                method="online_form",
                deadline="30_days",
            ),
            expiration=expiration,
            change_notification=True,
        )

        return Receipt(
            receipt_id=f"fnr-{now.year}-{uuid.uuid4().hex[:8]}",
            version=self.DEFAULT_RECEIPT_VERSION,
            generated_at=now,
            legal_version=self.ruleset.legal_version,
            life_event=facts.life_event,
            jurisdiction=facts.jurisdiction,
            facts_assumed=facts.model_dump(),
            elements=elements,
            language_variant=facts.language_variant,
        )
