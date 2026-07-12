"""In-memory receipt store."""

from fairnotice import Receipt

_receipts: dict[str, Receipt] = {}


def save_receipt(receipt: Receipt) -> None:
    """Persist a generated receipt in memory."""
    _receipts[receipt.receipt_id] = receipt


def get_receipt(receipt_id: str) -> Receipt | None:
    """Retrieve a previously generated receipt, if present."""
    return _receipts.get(receipt_id)


def list_receipts(owner_id: str | None = None) -> list[Receipt]:
    """Return saved receipts, optionally filtered by owner."""
    items = list(_receipts.values())
    if owner_id:
        items = [r for r in items if r.owner_id == owner_id]
    return items


def assign_owner(receipt_id: str, owner_id: str) -> Receipt | None:
    """Assign an owner to an existing receipt."""
    receipt = _receipts.get(receipt_id)
    if receipt is None:
        return None
    receipt.owner_id = owner_id
    return receipt


def add_share_token(receipt_id: str, token: str) -> Receipt | None:
    """Record a share token on a receipt."""
    receipt = _receipts.get(receipt_id)
    if receipt is None:
        return None
    if token not in receipt.share_tokens:
        receipt.share_tokens.append(token)
    return receipt


def reset_receipts() -> None:
    """Clear all receipts — intended for tests."""
    _receipts.clear()
