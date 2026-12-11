from farm_merge_valet.gui.activity_feed import (
    CRATES,
    HARVEST,
    MERGE,
    ORDERS,
    SessionActivity,
    describe,
    describe_now,
    wait_reason,
)


def test_merge_is_described_in_russian_with_tiers() -> None:
    entry = describe(
        "action.confirmed",
        {"effect": "merge", "item_name": "sugarcane", "item_tier": 1},
    )

    assert entry is not None
    assert entry.category == MERGE
    assert entry.text == "Объединение: сахарный тростник 1 → 2"


def test_crate_entry_counts_every_spawned_crate() -> None:
    entry = describe("crate.claim_completed", {"spawned": 29, "remaining": 31})

    assert entry is not None
    assert (entry.category, entry.count) == (CRATES, 29)
    assert entry.text == "Открыто ящиков: 29 (осталось 31)"


def test_routine_events_are_not_listed() -> None:
    assert describe("interaction.planned", {}) is None
    assert describe("runtime.snapshot_summary", {}) is None
    assert describe("crate.claim_completed", {"spawned": 0}) is None


def test_wait_reasons_are_translated() -> None:
    assert wait_reason("promotional-popup") == "закрываю рекламу"
    assert wait_reason("farm visit open is still resolving") == "открываю вокзал"
    assert wait_reason("something new") == "something new"


def test_now_line_follows_phase_and_waits() -> None:
    assert describe_now("planner.phase_changed", {"phase": "CLAIM_CRATES"}, "") == (
        "Открываю ящики"
    )
    assert describe_now("bot.waiting", {"reason": "promotional-popup"}, "") == (
        "Жду: закрываю рекламу"
    )


def test_session_activity_keeps_counters_and_newest_first() -> None:
    activity = SessionActivity(limit=2)

    activity.record("10:00:00", "interaction.confirmed", {"interaction_kind": "producer"}, "")
    activity.record("10:00:01", "crate.claim_completed", {"spawned": 5}, "")
    activity.record("10:00:02", "shop.order_claimed", {"shop_id": "dairy", "recipe_id": "x"}, "")

    assert activity.counters == {HARVEST: 1, CRATES: 5, ORDERS: 1}
    assert [timestamp for timestamp, _ in activity.recent] == ["10:00:02", "10:00:01"]
    assert activity.recent[0][1].text == "Молочная: забран заказ «x»"

    activity.reset()
    assert activity.counters == {}
    assert not activity.recent


def test_technical_wait_reasons_become_plain_russian() -> None:
    assert wait_reason("crates capability unavailable") == "игра не даёт сделать: ящики"
    assert wait_reason(
        "shovel-handler,reward-interaction-handler,upgrade-card-handler,crate-inventory-not-found"
    ) == ("ищу нужные функции игры на этой карте")
    assert wait_reason("game scene transition is still resolving") == "переход между сценами"
    assert wait_reason("travel-summary-reward") == "итоги поездки на поезде"
    assert wait_reason("authoritative shop-order state unavailable") == "жду данные от игры"
