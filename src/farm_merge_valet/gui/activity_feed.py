"""Plain-Russian descriptions of bot events for the dashboard.

The bot logs structured events (``event`` name plus a ``context`` dict). This
module turns the ones a player cares about into short Russian sentences, keeps
per-session counters and remembers the most recent actions.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

# Categories double as counter keys and as chart series.
MERGE = "merge"
CRATES = "crates"
HARVEST = "harvest"
CLEAR = "clear"
ORDERS = "orders"
VISITS = "visits"
OTHER = "other"
PROBLEM = "problem"

COUNTER_LABELS: tuple[tuple[str, str], ...] = (
    (MERGE, "Объединений"),
    (CRATES, "Ящиков"),
    (HARVEST, "Урожай"),
    (CLEAR, "Расчищено"),
    (ORDERS, "Заказов"),
    (VISITS, "Поездок"),
)

_ITEM_NAMES = {
    "wheat": "пшеница",
    "carrot": "морковь",
    "corn": "кукуруза",
    "sugarcane": "сахарный тростник",
    "potato": "картофель",
    "tomato": "помидор",
    "pumpkin": "тыква",
    "strawberry": "клубника",
    "sunflower": "подсолнух",
    "cotton": "хлопок",
    "apple": "яблоко",
    "chicken": "курица",
    "cow": "корова",
    "goat": "коза",
    "sheep": "овца",
    "pig": "свинья",
    "duck": "утка",
    "egg": "яйцо",
    "milk": "молоко",
    "cheese": "сыр",
    "flour": "мука",
    "bread": "хлеб",
    "wool": "шерсть",
    "omelet": "омлет",
    "carrot_bread": "морковный хлеб",
    "rock_small": "маленький камень",
    "rock": "камень",
    "tree": "дерево",
    "bush": "куст",
}

_SHOP_NAMES = {
    "dairy": "Молочная",
    "market": "Рынок",
    "bakery": "Пекарня",
    "kitchen": "Кухня",
}

_WAIT_REASONS = {
    "game backend connection is unavailable": "нет связи с сервером игры",
    "promotional-popup": "закрываю рекламу",
    "reward-popup": "закрываю окно награды",
    "level-up": "новый уровень",
    "daily-bonus-collect": "забираю ежедневный бонус",
    "farm visit open is still resolving": "открываю вокзал",
    "farm visit start is still resolving": "еду на поезде",
    "farm visit return is still resolving": "возвращаюсь домой",
    "farm visit claim is still resolving": "собираю на чужой ферме",
    "farm visit destination is not ready": "жду, пока выберется ферма для поездки",
    "authoritative runtime snapshot unavailable": "жду ответа игры",
    "authoritative board state unavailable": "жду, пока игра покажет поле",
    "game scene transition is still resolving": "переход между сценами",
    "event enter is still resolving": "переход на остров ивента",
    "event return is still resolving": "возврат с острова домой",
    "event dismiss is still resolving": "закрываю окно ивента",
    "event explore is still resolving": "открываю участок острова",
    "event exploration state is incomplete": "жду данные острова",
    "failed item actions are cooling down before retry": "пауза перед повтором неудачного хода",
    "the game is finishing another crate claim": "игра ещё открывает прошлые ящики",
    "the submitted shop action is still resolving": "жду подтверждения заказа",
    "submitted marketplace purchase is still resolving": "жду подтверждения покупки на рынке",
    "submitted land expansion is still resolving": "жду покупки земли",
    "submitted building repair is still resolving": "жду ремонта здания",
    "game heartbeat is not advancing": "игра подвисла или свёрнута",
    "island workers are still clearing": "на острове работник ещё расчищает — жду добычу",
}

_OVERLAYS = {
    "level-up": "новый уровень",
    "daily-bonus-collect": "забираю ежедневный бонус",
    "daily-bonus-transition": "ежедневный бонус",
    "daily-challenge": "окно ежедневного задания",
    "timed-event": "окно ивента",
    "timed-event-transition": "окно ивента",
    "sticker-pack-skip": "набор наклеек",
    "sticker-raffle-proposal": "розыгрыш наклеек",
    "sticker-pack-transition": "открываю набор наклеек",
    "sticker-pack-collect": "забираю наклейки",
    "sticker-set-collect": "забираю награду за наклейки",
    "sticker-set-transition": "наклейки",
    "sticker-album-started": "новый альбом наклеек",
    "sticker-album-transition": "альбом наклеек",
    "reward-popup": "закрываю окно награды",
    "travel-summary-reward": "итоги поездки на поезде",
    "like-claim": "забираю лайки",
    "building-upgrade": "окно улучшения здания",
    "promotional-popup": "закрываю рекламу",
    "push-notification-opt-in": "закрываю окно уведомлений",
    "disconnected": "игра потеряла связь",
    "session-replaced": "игра открыта в другом месте",
}

_CAPABILITIES = {
    "crates": "ящики",
    "merge drop": "объединение",
    "board": "поле",
    "tile interaction": "сбор урожая",
    "board interaction": "сбор урожая",
    "farm visits": "поезд",
    "shops": "заказы",
    "marketplace": "рынок",
    "obstacle clearing": "расчистка",
    "item removal": "удаление предметов",
    "reward interaction": "награды",
    "upgrade-card interaction": "карточки улучшений",
    "reward-container interaction": "сундуки",
    "storage bubbles": "пузыри хранилища",
    "land expansion": "покупка земли",
}


def item_name(raw: object) -> str:
    """Return a readable (Russian where known) item name."""
    if not isinstance(raw, str) or not raw:
        return "предмет"
    key = raw.removeprefix("recipe_")
    if key in _ITEM_NAMES:
        return _ITEM_NAMES[key]
    for suffix in ("_small", "_medium", "_large"):
        base = key.removesuffix(suffix)
        if base != key and base in _ITEM_NAMES:
            return _ITEM_NAMES[base]
    return key.replace("_", " ")


def wait_reason(raw: object) -> str:
    """Translate a ``bot.waiting`` reason into Russian."""
    if not isinstance(raw, str) or not raw:
        return "жду"
    text = raw.rstrip(".")
    if text in _WAIT_REASONS:
        return _WAIT_REASONS[text]
    if text in _OVERLAYS:
        return _OVERLAYS[text]
    if text.endswith(" capability unavailable"):
        name = text.removesuffix(" capability unavailable")
        return f"игра не даёт сделать: {_CAPABILITIES.get(name, name)}"
    if "-not-found" in text or text.endswith("-handler") or ",reward-" in text:
        return "ищу нужные функции игры на этой карте"
    if text.startswith("authoritative ") and text.endswith(" unavailable"):
        return "жду данные от игры"
    if text.endswith("overlay is open; automatic dismissal is disabled"):
        return "открыто окно игры (автозакрытие выключено)"
    if text.startswith("unsupported game overlay is open"):
        return "открыто незнакомое окно игры (если не закроется само — закройте вручную)"
    if text.startswith("event automation is disabled for"):
        return "ивент выключен в настройках"
    if text.startswith("game onboarding is open"):
        return "открыто обучение игры — пройдите его вручную"
    if "still resolving" in text:
        return "жду ответа игры"
    return text


def _shop(raw: object) -> str:
    if isinstance(raw, str) and raw in _SHOP_NAMES:
        return _SHOP_NAMES[raw]
    return item_name(raw).capitalize()


@dataclass(frozen=True)
class ActivityEntry:
    category: str
    text: str
    count: int = 1


def describe(event: str | None, context: dict[str, object]) -> ActivityEntry | None:
    """Describe a completed action, or return None for events not worth showing."""
    if not event:
        return None
    if event == "action.confirmed":
        effect = str(context.get("effect", ""))
        name = item_name(context.get("item_name"))
        tier = context.get("item_tier")
        if effect == "merge":
            if isinstance(tier, int):
                return ActivityEntry(MERGE, f"Объединение: {name} {tier} → {tier + 1}")
            return ActivityEntry(MERGE, f"Объединение: {name}")
        return ActivityEntry(OTHER, f"Перемещён предмет: {name}")
    if event == "lucky_merge.confirmed":
        return ActivityEntry(MERGE, "Удачное объединение")
    if event == "interaction.confirmed":
        kind = str(context.get("interaction_kind", ""))
        name = item_name(context.get("blueprint_id"))
        if kind in {"producer", "depleted-producer"}:
            return ActivityEntry(HARVEST, f"Собран урожай: {name}")
        if kind == "clear":
            return ActivityEntry(CLEAR, f"Расчистка: {name}")
        if kind == "obstacle-loot":
            return ActivityEntry(CLEAR, f"Забрана добыча с препятствия: {name}")
        if kind == "immediate":
            return ActivityEntry(HARVEST, f"Забрано: {name}")
        if str(context.get("blueprint_id", "")).startswith("daily_challenge"):
            return ActivityEntry(OTHER, "Daily Quests: открыт подарок")
        if kind == "reward":
            return ActivityEntry(OTHER, f"Открыта награда: {name}")
        return ActivityEntry(OTHER, f"Нажато: {name}")
    if event == "crate.claim_completed":
        spawned = context.get("spawned")
        remaining = context.get("remaining")
        if not isinstance(spawned, int) or spawned <= 0:
            return None
        tail = f" (осталось {remaining})" if isinstance(remaining, int) else ""
        return ActivityEntry(CRATES, f"Открыто ящиков: {spawned}{tail}", spawned)
    if event in {"shop.order_claimed", "shop.order_started"}:
        shop = _shop(context.get("shop_id"))
        recipe = item_name(context.get("recipe_id"))
        if event == "shop.order_claimed":
            return ActivityEntry(ORDERS, f"{shop}: забран заказ «{recipe}»")
        return ActivityEntry(OTHER, f"{shop}: начат заказ «{recipe}»")
    if event == "marketplace.purchase_confirmed":
        offer = str(context.get("policy_key", "товар"))
        free = context.get("payment_type") == "free"
        label = offer.removeprefix("free:").removesuffix("_no_ads").replace("_", " ")
        return ActivityEntry(OTHER, f"Рынок: {'бесплатно забрано' if free else 'куплено'} {label}")
    if event == "farm_visit.start_confirmed":
        return ActivityEntry(VISITS, "Поезд: поехал на чужую ферму")
    if event == "farm_visit.claim_confirmed":
        return ActivityEntry(OTHER, "Чужая ферма: собрана награда")
    if event == "farm_visit.return_confirmed":
        return ActivityEntry(OTHER, "Поезд: вернулся домой")
    if event == "land_expansion.confirmed":
        return ActivityEntry(OTHER, "Куплен новый участок земли")
    if event == "building_repair.confirmed":
        return ActivityEntry(OTHER, "Починено здание")
    if event == "storage_bubble.confirmed":
        return ActivityEntry(OTHER, "Лопнут пузырь хранилища")
    if event == "event.reward_claimed":
        return ActivityEntry(OTHER, "Ивент: забрана награда")
    if event == "timer.free_skip":
        return ActivityEntry(OTHER, "Бесплатно пропущен таймер")
    if event == "workers.extra_purchased":
        gems = context.get("gems")
        days = context.get("days")
        text = "Куплен дополнительный рабочий"
        if isinstance(gems, int):
            text += f" за {gems} кристаллов"
        if isinstance(days, int):
            text += f" на {days} дн."
        return ActivityEntry(OTHER, text)
    if event == "discovery.rewards_claimed":
        count = context.get("claimed_count")
        gems = context.get("gems")
        text = "Discovery Book: забрано наград"
        if isinstance(count, int):
            text += f": {count}"
        if isinstance(gems, int) and gems:
            text += f" (+{gems} кристаллов)"
        return ActivityEntry(OTHER, text)
    if event == "event.enter_confirmed":
        return ActivityEntry(OTHER, "Ивент: переход на остров")
    if event == "event.explore_confirmed":
        return ActivityEntry(OTHER, "Ивент: открыт новый участок острова")
    if event == "event.return_confirmed":
        return ActivityEntry(OTHER, "Ивент: возврат на ферму")
    if event == "farm_visit.not_confirmed":
        return ActivityEntry(PROBLEM, "Поезд: игра не ответила, попробую позже")
    if event == "overlay.unsupported_persistent":
        return ActivityEntry(PROBLEM, "Незнакомое окно игры мешает — закройте его вручную")
    if event in {"app.worker_failed", "bot.unhandled_error", "browser.startup_failed"}:
        return ActivityEntry(PROBLEM, "Ошибка — подробности на странице «Журнал»")
    return None


_PHASES = {
    "MERGE": "объединяю предметы",
    "CLAIM_CRATES": "открываю ящики",
    "INTERACT_TILES": "собираю урожай и расчищаю",
    "SHOPS": "выполняю заказы",
    "MARKETPLACE": "проверяю рынок",
    "FARM_VISITS": "еду на поезде",
    "EVENTS": "ивент-остров",
    "LAND_EXPANSION": "покупаю землю",
    "BUILDING_REPAIRS": "чиню здания",
}


def describe_now(event: str | None, context: dict[str, object], message: str) -> str | None:
    """Return a Russian 'what the bot is doing right now' line, if the event changes it."""
    if event == "bot.waiting":
        return f"Жду: {wait_reason(context.get('reason'))}"
    if event == "bot.idle":
        return "Нечего делать — проверю снова через несколько секунд"
    if event == "bot.paused":
        return "На паузе"
    if event == "bot.stopped":
        return "Остановлен"
    if event == "planner.phase_changed":
        phase = str(context.get("phase", ""))
        return _PHASES.get(phase, phase.replace("_", " ").lower()).capitalize()
    if event in {"action.planned", "action.submitted"}:
        name = item_name(context.get("item_name"))
        tier = context.get("item_tier")
        suffix = f" {tier} → {tier + 1}" if isinstance(tier, int) else ""
        return f"Объединяю: {name}{suffix}"
    if event == "crate.claim_started":
        return "Открываю ящики"
    if event == "shop.action_submitted":
        return f"{_shop(context.get('shop_id'))}: заказ «{item_name(context.get('recipe_id'))}»"
    if event == "overlay.dismissed":
        return "Закрываю окно игры"
    if event == "runtime.ready":
        return "Игра готова, начинаю"
    if event == "browser.ready":
        return "Браузер готов, подключаюсь к игре"
    entry = describe(event, context)
    return entry.text if entry is not None else None


@dataclass
class SessionActivity:
    """Live dashboard state for the current bot session."""

    limit: int = 40
    counters: dict[str, int] = field(default_factory=dict)
    recent: deque[tuple[str, ActivityEntry]] = field(default_factory=deque)
    now: str = "Бот не запущен"

    def reset(self) -> None:
        self.counters.clear()
        self.recent.clear()
        self.now = "Бот не запущен"

    def record(
        self, timestamp: str, event: str | None, context: dict[str, object], message: str
    ) -> bool:
        """Apply one log event. Returns True when anything visible changed."""
        changed = False
        entry = describe(event, context)
        if entry is not None:
            self.counters[entry.category] = self.counters.get(entry.category, 0) + entry.count
            self.recent.appendleft((timestamp, entry))
            while len(self.recent) > self.limit:
                self.recent.pop()
            changed = True
        now = describe_now(event, context, message)
        if now is not None and now != self.now:
            self.now = now
            changed = True
        return changed
