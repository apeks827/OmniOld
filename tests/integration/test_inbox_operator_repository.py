"""Focused repository tests for operator inbox metadata persistence."""

import pytest

from opti.core.errors import ConflictError
from opti.domains.inbox.repository import InboxRepository


@pytest.mark.asyncio
async def test_operator_metadata_lookup_and_unbounded_idempotency(test_db):
    repo = InboxRepository(test_db)

    item = await repo.create_item(
        text="Operator ingress",
        source="operator:telegram",
        operator_source_ref="telegram:message:501",
        operator_idempotency_key="telegram:idempotency:501",
        operator_actor_json='{"kind":"telegram_user","id":"42"}',
    )

    by_source_ref = await repo.get_operator_item(
        source="operator:telegram",
        source_ref="telegram:message:501",
    )
    by_idempotency_key = await repo.get_operator_item(
        source="operator:telegram",
        idempotency_key="telegram:idempotency:501",
    )

    assert by_source_ref is not None
    assert by_idempotency_key is not None
    assert by_source_ref.id == item.id
    assert by_idempotency_key.id == item.id
    assert by_source_ref.external_id is None
    assert by_source_ref.sync_error is None

    with pytest.raises(ConflictError):
        await repo.create_item(
            text="Duplicate operator ingress",
            source="operator:telegram",
            operator_idempotency_key="telegram:idempotency:501",
        )
