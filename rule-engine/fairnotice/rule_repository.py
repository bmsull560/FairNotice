"""In-memory editable rule repository with version history."""

from __future__ import annotations

from datetime import datetime, timezone

from .editable_rule import EditableRule, RuleStatus


class RuleRepository:
    """Stores editable rules and their version history in memory."""

    def __init__(self) -> None:
        # rule_id -> list of EditableRule versions, newest first.
        self._history: dict[str, list[EditableRule]] = {}

    def list_rules(self) -> list[EditableRule]:
        """Return the latest version of each rule."""
        return [versions[0] for versions in self._history.values()]

    def get_rule(self, rule_id: str) -> EditableRule | None:
        """Return the latest version of a rule."""
        versions = self._history.get(rule_id)
        return versions[0] if versions else None

    def get_history(self, rule_id: str) -> list[EditableRule]:
        """Return all versions of a rule, newest first."""
        return list(self._history.get(rule_id, []))

    def save(self, rule: EditableRule) -> EditableRule:
        """Save a new version of a rule."""
        rule.updated_at = datetime.now(timezone.utc)
        versions = self._history.get(rule.rule_id, [])
        self._history[rule.rule_id] = [rule, *versions]
        return rule

    def create_draft(self, base_rule: EditableRule, maintainer: str) -> EditableRule:
        """Create a new draft version from an existing rule."""
        draft = base_rule.model_copy(deep=True)
        draft.status = RuleStatus.DRAFT
        draft.bump_version()
        draft.approved_by = None
        draft.approval_notes = None
        draft.maintainer = maintainer
        draft.created_at = datetime.now(timezone.utc)
        draft.updated_at = datetime.now(timezone.utc)
        return self.save(draft)

    def submit_for_approval(self, rule_id: str) -> EditableRule | None:
        rule = self.get_rule(rule_id)
        if rule is None or rule.status != RuleStatus.DRAFT:
            return None
        rule.status = RuleStatus.PENDING
        rule.updated_at = datetime.now(timezone.utc)
        return rule

    def approve(self, rule_id: str, approver: str, notes: str = "") -> EditableRule | None:
        rule = self.get_rule(rule_id)
        if rule is None or rule.status != RuleStatus.PENDING:
            return None
        rule.status = RuleStatus.PUBLISHED
        rule.approved_by = approver
        rule.approval_notes = notes or None
        rule.updated_at = datetime.now(timezone.utc)
        return rule

    def archive(self, rule_id: str) -> EditableRule | None:
        rule = self.get_rule(rule_id)
        if rule is None:
            return None
        rule.status = RuleStatus.ARCHIVED
        rule.updated_at = datetime.now(timezone.utc)
        return rule

    def load_defaults(self, rules: list[EditableRule]) -> None:
        """Seed the repository with default rules."""
        for rule in rules:
            self.save(rule)


# Global repository instance seeded with the Ohio job-loss rules.
_default_repository: RuleRepository | None = None


def get_default_repository() -> RuleRepository:
    global _default_repository
    if _default_repository is None:
        from .rules.job_loss import editable_job_loss_rules

        _default_repository = RuleRepository()
        _default_repository.load_defaults(editable_job_loss_rules())
    return _default_repository


def reset_default_repository() -> None:
    global _default_repository
    _default_repository = None
