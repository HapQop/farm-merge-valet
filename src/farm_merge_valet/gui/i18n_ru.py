"""Russian translation of the desktop interface.

The GUI is written with English literals. Instead of rewriting every page, this
module translates text at the Qt boundary:

* Python-side Qt text setters (``setText``, ``setToolTip``, ``setWindowTitle``…)
  are wrapped so that new text is translated the moment the GUI sets it.
* Every window is walked when it is shown, and visible windows are re-walked
  periodically, to catch text passed to widget constructors.
* Qt's own standard texts (OK, Cancel, Yes, No…) come from ``qtbase_ru``.

Only display text changes. Combo boxes keep their data values, configuration
keys and log records stay in English, and widget object names are untouched.
Set ``FMV_LANG=en`` to start the application in English.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from functools import partial

from PySide6.QtCore import QEvent, QLibraryInfo, QObject, QTimer, QTranslator
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QComboBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QSystemTrayIcon,
    QTableWidget,
    QTabWidget,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QTreeWidgetItemIterator,
    QWidget,
)

# ---------------------------------------------------------------------------
# Exact phrases
# ---------------------------------------------------------------------------

EXACT: dict[str, str] = {
    # --- Main window, navigation, tray -------------------------------------
    "OVERVIEW": "Обзор",
    "AUTOMATION": "Автоматизация",
    "SYSTEM": "Система",
    "Dashboard": "Панель",
    "Statistics": "Статистика",
    "Items": "Предметы",
    "Shops": "Магазины",
    "Buildings": "Здания",
    "Marketplace": "Рынок",
    "Settings": "Настройки",
    "Logs": "Журнал",
    "Browser": "Браузер",
    "Application sections": "Разделы приложения",
    "Show dashboard": "Показать панель",
    "Start bot": "Запустить бота",
    "Stop bot": "Остановить бота",
    "Pause bot": "Приостановить бота",
    "Resume bot": "Продолжить работу бота",
    "Toggle compact overlay": "Показать/скрыть мини-панель",
    "Show compact overlay": "Показать мини-панель",
    "Hide compact overlay": "Скрыть мини-панель",
    "Quit": "Выход",
    "Click to see what's new.": "Нажмите, чтобы узнать, что нового.",
    "Farm Merge Valet — Shutting down": "Farm Merge Valet — завершение работы",
    "Farm Merge Valet · Compact": "Farm Merge Valet — мини-панель",
    "Recent application activity": "Последние действия приложения",
    "Configuration could not be loaded": "Не удалось загрузить настройки",
    "Restart required": "Нужен перезапуск",
    "Save failed": "Не удалось сохранить",
    "Game data update available": "Доступно обновление данных игры",
    "Open Browser and select Update to refresh cached game data and assets.": (
        "Откройте раздел «Браузер» и нажмите «Обновить», чтобы обновить "
        "сохранённые данные и ресурсы игры."
    ),
    "Statistics reset": "Статистика сброшена",
    # --- Bot controls and states -------------------------------------------
    "Start": "Старт",
    "Stop": "Стоп",
    "Pause": "Пауза",
    "Resume": "Продолжить",
    "Stopped": "Остановлен",
    "Starting": "Запускается",
    "Running": "Работает",
    "Idle": "Ожидание",
    "Paused": "На паузе",
    "Resuming": "Возобновляется",
    "Stopping": "Останавливается",
    "Error": "Ошибка",
    "Not checked": "Не проверено",
    "Waiting": "Ожидание",
    "No activity yet": "Пока нет действий",
    "game frame available": "окно игры доступно",
    "waiting for game": "ожидание игры",
    # --- Dashboard ----------------------------------------------------------
    "Control automation and review live state.": ("Управление автоматизацией и текущее состояние."),
    "Automation is active. Monitor the latest activity for progress and warnings.": (
        "Автоматизация работает. Следите за последними действиями и предупреждениями."
    ),
    "Open the managed game, then start automation when the browser is ready.": (
        "Откройте игру в управляемом браузере и запустите автоматизацию, когда браузер будет готов."
    ),
    "Keep the managed game open while Farm Merge Valet prepares the runtime.": (
        "Не закрывайте игру, пока Farm Merge Valet готовит подключение."
    ),
    "Review the latest activity, then resume automation when ready.": (
        "Проверьте последние действия и продолжите автоматизацию, когда будете готовы."
    ),
    "Waiting for automation to stop safely.": "Ожидание безопасной остановки автоматизации.",
    "Mode": "Режим",
    "Runtime": "Подключение к игре",
    "Phase": "Этап",
    "Last activity": "Последнее действие",
    "Next step": "Следующий шаг",
    "Application version": "Версия приложения",
    "What's new": "Что нового",
    "Skip this version": "Пропустить эту версию",
    "Release notes": "Список изменений",
    "Download": "Скачать",
    "· Loading release notes…": "· Загрузка списка изменений…",
    "· <a href='release-notes'>What's new</a>": ("· <a href='release-notes'>Что нового</a>"),
    # Automation phases (shown title-cased on the dashboard)
    "Interact Tiles": "Взаимодействие с клетками",
    "Claim Crates": "Открытие ящиков",
    "Merge": "Объединение",
    "Farm Visits": "Поездки на фермы",
    "Land Expansion": "Расширение земли",
    "Building Repairs": "Ремонт зданий",
    # --- Browser page -------------------------------------------------------
    "Manage the dedicated browser, game connection, and local asset cache.": (
        "Управление отдельным браузером, подключением к игре и локальным кэшем ресурсов."
    ),
    "Reset browser configuration": "Сбросить настройки браузера",
    "Browser connection": "Подключение браузера",
    "Managed browser status": "Состояние управляемого браузера",
    "Preferred browser": "Предпочитаемый браузер",
    "Status": "Состояние",
    "Game platform": "Игровая площадка",
    "Launch automatically when needed": "Запускать автоматически при необходимости",
    "Restart frozen game automatically": "Перезапускать зависшую игру",
    "Recovery attempts before stopping (0 = unlimited)": (
        "Попыток восстановления до остановки (0 = без ограничений)"
    ),
    "Launch browser": "Запустить браузер",
    "Restart": "Перезапустить",
    "Refresh": "Обновить",
    "Launch managed browser": "Запустить управляемый браузер",
    "Restart managed browser": "Перезапустить управляемый браузер",
    "Refresh managed browser status": "Обновить состояние управляемого браузера",
    "Actions": "Действия",
    "Advanced connection": "Расширенные настройки подключения",
    "Game page override": "Свой адрес страницы игры",
    "Browser executable": "Исполняемый файл браузера",
    "Browser profile directory": "Папка профиля браузера",
    "Tab title filter": "Фильтр по заголовку вкладки",
    "CDP port": "Порт CDP",
    "Close managed browser when quitting": "Закрывать управляемый браузер при выходе",
    "Game data": "Данные игры",
    "Game data and asset status": "Состояние данных и ресурсов игры",
    "Synchronize": "Синхронизировать",
    "Synchronize game data and assets": "Синхронизировать данные и ресурсы игры",
    "Advanced storage": "Расширенные настройки хранения",
    "Catalog directory": "Папка каталога",
    "Atlas cache directory": "Папка кэша атласов",
    "Clear cache": "Очистить кэш",
    "Clear cached game data and assets": "Очистить сохранённые данные и ресурсы игры",
    "Cache maintenance": "Обслуживание кэша",
    "Browse": "Обзор",
    "Update": "Обновить",
    "Stop browser": "Остановить браузер",
    "Stop managed browser": "Остановить управляемый браузер",
    "Auto-detect": "Определить автоматически",
    "Checking browser…": "Проверка браузера…",
    "Launching managed browser…": "Запуск управляемого браузера…",
    "Restarting managed browser…": "Перезапуск управляемого браузера…",
    "Stopping managed browser…": "Остановка управляемого браузера…",
    "Synchronizing game data and assets…": "Синхронизация данных и ресурсов игры…",
    "Clearing cached game data and assets...": "Очистка сохранённых данных и ресурсов игры...",
    "Local game data and asset cache cleared": "Локальный кэш данных и ресурсов игры очищен",
    "Starting managed browser": "Запуск управляемого браузера",
    "Managed browser is not running": "Управляемый браузер не запущен",
    "Managed browser launched": "Управляемый браузер запущен",
    "Managed browser restarted": "Управляемый браузер перезапущен",
    "Managed browser stopped": "Управляемый браузер остановлен",
    "A compatible managed browser is not running.": ("Совместимый управляемый браузер не запущен."),
    "Stop the bot before changing the managed browser.": (
        "Остановите бота, прежде чем менять управляемый браузер."
    ),
    "Stop the bot before synchronizing game data and assets.": (
        "Остановите бота перед синхронизацией данных и ресурсов игры."
    ),
    "Stop the bot before clearing cached game data and assets.": (
        "Остановите бота перед очисткой сохранённых данных и ресурсов игры."
    ),
    "Stop the bot before synchronizing the game catalog.": (
        "Остановите бота перед синхронизацией каталога игры."
    ),
    "Catalog and atlas cache directories must not overlap.": (
        "Папки каталога и кэша атласов не должны пересекаться."
    ),
    "Browser settings saved · restart to apply": (
        "Настройки браузера сохранены — перезапустите, чтобы применить"
    ),
    "Settings saved · restart bot to apply": (
        "Настройки сохранены — перезапустите бота, чтобы применить"
    ),
    "Another background operation is already in progress.": (
        "Другая фоновая операция уже выполняется."
    ),
    "Statistics storage is unavailable.": "Хранилище статистики недоступно.",
    "Stop managed browser?": "Остановить управляемый браузер?",
    "This closes only the verified Farm Merge Valet browser profile. Continue?": (
        "Будет закрыт только проверенный профиль браузера Farm Merge Valet. Продолжить?"
    ),
    "Restart managed browser?": "Перезапустить управляемый браузер?",
    "Clear local cache?": "Очистить локальный кэш?",
    "Preparing the managed browser…": "Подготовка управляемого браузера…",
    "Waiting for the game to finish loading…": "Ожидание окончания загрузки игры…",
    "The managed browser closed during synchronization.": (
        "Управляемый браузер закрылся во время синхронизации."
    ),
    "The managed browser is not compatible with catalog synchronization.": (
        "Управляемый браузер не поддерживает синхронизацию каталога."
    ),
    "Discovering game catalog…": "Поиск каталога игры…",
    # --- Catalog onboarding / sync ------------------------------------------
    "Connect your game catalog": "Подключите каталог игры",
    "Items, tiers, shops, buildings, recipes, and marketplace offers are discovered "
    "from your running game. Open the managed game and synchronize once to "
    "configure them here.": (
        "Предметы, уровни, магазины, здания, рецепты и предложения рынка "
        "считываются из запущенной игры. Откройте игру в управляемом браузере "
        "и один раз выполните синхронизацию, чтобы настроить их здесь."
    ),
    "No game catalog has been synchronized yet.": "Каталог игры ещё не синхронизирован.",
    "Catalog synchronization status": "Состояние синхронизации каталога",
    "Catalog synchronization progress": "Ход синхронизации каталога",
    "Open game and synchronize": "Открыть игру и синхронизировать",
    "Open the managed game and synchronize its catalog": (
        "Открыть игру в управляемом браузере и синхронизировать её каталог"
    ),
    "Synchronizing": "Синхронизация",
    "Game data update available · Synchronize to refresh assets": (
        "Доступно обновление данных игры — синхронизируйте, чтобы обновить ресурсы"
    ),
    "No compiled catalog found": "Собранный каталог не найден",
    "Compiled catalog available · Update status unknown": (
        "Собранный каталог есть — актуальность неизвестна"
    ),
    "Compiled catalog available · Not checked against the game": (
        "Собранный каталог есть — не сверен с игрой"
    ),
    "Catalog is current": "Каталог актуален",
    "Cached catalog is invalid or unsupported · Synchronize to rebuild": (
        "Сохранённый каталог повреждён или не поддерживается — синхронизируйте, чтобы пересобрать"
    ),
    "Refreshing upgrade-card and building progress…": (
        "Обновление прогресса карт улучшений и зданий…"
    ),
    "Upgrade progress unavailable": "Прогресс улучшений недоступен",
    "manual synchronization": "ручной синхронизации",
    "initial synchronization": "первой синхронизации",
    # --- Config save status --------------------------------------------------
    "Saved": "Сохранено",
    "Configuration status": "Состояние настроек",
    "Saving…": "Сохранение…",
    "Defaults restored": "Восстановлены значения по умолчанию",
    "Changes validate and autosave automatically.": (
        "Изменения проверяются и сохраняются автоматически."
    ),
    # --- Shortcut editor -----------------------------------------------------
    "Record": "Записать",
    "Clear": "Очистить",
    "Cancel": "Отмена",
    "Press shortcut…": "Нажмите сочетание клавиш…",
    "Try another shortcut…": "Попробуйте другое сочетание…",
    # --- Shared policy views -------------------------------------------------
    "Not applicable to this item": "Не применяется к этому предмету",
    "Not applicable": "Не применяется",
    "Collapse all": "Свернуть всё",
    "Expand all": "Развернуть всё",
    "Hide value": "Скрыть значение",
    "Show value": "Показать значение",
    "Mixed": "Частично",
    "Applied": "Применено",
    "Use default": "По умолчанию",
    "Unknown": "Неизвестно",
    "All": "Все",
    # --- Reset dialogs --------------------------------------------------------
    "Reset statistics?": "Сбросить статистику?",
    "Permanently erase all locally stored statistics? This does not remove diagnostic logs.": (
        "Безвозвратно удалить всю локальную статистику? Диагностические журналы "
        "при этом не удаляются."
    ),
    "Reset item policies?": "Сбросить правила предметов?",
    "Restore recommended item behavior and remove all custom item choices?": (
        "Вернуть рекомендуемое поведение предметов и удалить все ваши настройки предметов?"
    ),
    "Reset shop policies?": "Сбросить правила магазинов?",
    "Restore recommended shop and recipe behavior and remove all custom choices?": (
        "Вернуть рекомендуемое поведение магазинов и рецептов и удалить все ваши настройки?"
    ),
    "Reset marketplace policies?": "Сбросить правила рынка?",
    "Restore the recommended free-claim and paid-offer choices?": (
        "Вернуть рекомендуемые настройки бесплатных наград и платных предложений?"
    ),
    "Reset building policies?": "Сбросить правила зданий?",
    "Restore the recommended choice for every repairable building?": (
        "Вернуть рекомендуемую настройку для каждого здания, которое можно отремонтировать?"
    ),
    "Reset browser configuration?": "Сбросить настройки браузера?",
    "Restore browser, game connection, and asset-cache configuration?": (
        "Вернуть настройки браузера, подключения к игре и кэша ресурсов?"
    ),
    "Reset settings?": "Сбросить настройки?",
    "Restore workflow, safeguard, timing, shortcut, startup, notification, and "
    "appearance settings? Browser configuration and individual feature policies "
    "will be preserved.": (
        "Вернуть настройки сценариев, защиты ресурсов, задержек, горячих клавиш, "
        "запуска, уведомлений и внешнего вида? Настройки браузера и правила "
        "отдельных функций сохранятся."
    ),
    "Reset everything?": "Сбросить всё?",
    "Restore every Farm Merge Valet setting and remove all item, shop, building, "
    "and recipe overrides?": (
        "Вернуть все настройки Farm Merge Valet и удалить все ваши правила "
        "предметов, магазинов, зданий и рецептов?"
    ),
    # --- Statistics export / logs export --------------------------------------
    "Export statistics": "Экспорт статистики",
    "JSON files (*.json);;CSV files (*.csv)": "Файлы JSON (*.json);;Файлы CSV (*.csv)",
    "Exporting statistics": "Экспорт статистики",
    "Save logs": "Сохранить журнал",
    "Log files (*.log);;Text files (*.txt)": ("Файлы журнала (*.log);;Текстовые файлы (*.txt)"),
    # --- Buildings page --------------------------------------------------------
    "Building policies": "Правила зданий",
    "Choose which placed buildings may be repaired automatically.": (
        "Выберите, какие построенные здания можно ремонтировать автоматически."
    ),
    "Reset building policies": "Сбросить правила зданий",
    "Loading buildings…": "Загрузка зданий…",
    "Preparing locally cached buildings, repair requirements, and controls.": (
        "Подготовка сохранённых зданий, требований к ремонту и элементов управления."
    ),
    "Shop": "Магазин",
    "Building": "Здание",
    "On board": "На поле",
    "Not on board": "Нет на поле",
    "Unavailable": "Недоступно",
    "Workshops": "Мастерские",
    "Repaired": "Отремонтировано",
    "Ready": "Готово",
    "Repairing": "Ремонтируется",
    "Ready to repair": "Можно ремонтировать",
    "Building repair policies": "Правила ремонта зданий",
    "Search buildings and requirements…": "Поиск зданий и требований…",
    "Search buildings and requirements": "Поиск зданий и требований",
    "building groups": "группы зданий",
    "No buildings were discovered in the cached catalog": (
        "В сохранённом каталоге не найдено зданий"
    ),
    "Live status unavailable": "Текущее состояние недоступно",
    "Event Buildings": "Здания событий",
    "Decorative Buildings": "Декоративные здания",
    "Structures": "Постройки",
    "Group": "Группа",
    "Building / requirement": "Здание / требование",
    "Type": "Тип",
    "Availability": "Доступность",
    "Repair": "Ремонт",
    # --- Items page -------------------------------------------------------------
    "Item policies": "Правила предметов",
    "Configure automation behavior for every discovered item family.": (
        "Настройте поведение автоматизации для каждого найденного вида предметов."
    ),
    "Reset item policies": "Сбросить правила предметов",
    "Loading item policies…": "Загрузка правил предметов…",
    "Preparing locally cached item families and controls.": (
        "Подготовка сохранённых видов предметов и элементов управления."
    ),
    "Minimum to keep": "Сколько оставлять",
    "Item automation policies": "Правила автоматизации предметов",
    "Search item families and tiers…": "Поиск видов предметов и уровней…",
    "Search item families and tiers": "Поиск видов предметов и уровней",
    "item groups": "группы предметов",
    "No configurable item families have been discovered yet": (
        "Настраиваемые виды предметов пока не найдены"
    ),
    "Upgrade cards": "Карты улучшений",
    "Event": "Событие",
    "Item / tier": "Предмет / уровень",
    "Category": "Категория",
    "Enabled": "Включено",
    "Merge 5": "Объединение по 5",
    "Force lucky": "Удачное объединение",
    "Interact": "Взаимодействие",
    "Remove": "Удаление",
    # Item categories (shown title-cased)
    "Animals": "Животные",
    "Crops": "Растения",
    "Currencies": "Валюта",
    "Decorations": "Декорации",
    "Deliveries": "Доставки",
    "Ingredients": "Ингредиенты",
    "Map Areas": "Участки карты",
    "Obstacles": "Препятствия",
    "Resources": "Ресурсы",
    "Rewards": "Награды",
    "Shop Products": "Товары магазинов",
    "Supplies": "Припасы",
    "Transport": "Транспорт",
    "Uncategorized": "Без категории",
    "Upgrade Cards": "Карты улучшений",
    "Bonuses": "Бонусы",
    "Blockers": "Блокираторы",
    # --- Logs page -----------------------------------------------------------------
    "Structured application events from the shared logging pipeline.": (
        "События приложения из общего журнала."
    ),
    "Minimum log level": "Минимальный уровень журнала",
    "Minimum level": "Минимальный уровень",
    "Log export status": "Состояние экспорта журнала",
    "Application logs": "Журнал приложения",
    "Debug": "Отладка",
    "Info": "Информация",
    "Warning": "Предупреждение",
    # --- Marketplace page ---------------------------------------------------------
    "Choose exact flash candidates and genuine free claims to purchase automatically.": (
        "Выберите конкретные срочные предложения и настоящие бесплатные награды "
        "для автоматической покупки."
    ),
    "Reset marketplace policies": "Сбросить правила рынка",
    "Loading marketplace…": "Загрузка рынка…",
    "Preparing locally cached offers, item families, and controls.": (
        "Подготовка сохранённых предложений, видов предметов и элементов управления."
    ),
    "Free": "Бесплатно",
    "Marketplace purchase policies": "Правила покупок на рынке",
    "Search marketplace offers…": "Поиск предложений рынка…",
    "Search marketplace offers": "Поиск предложений рынка",
    "marketplace groups": "группы рынка",
    "Free Claims": "Бесплатные награды",
    "Family": "Вид",
    "Offer": "Предложение",
    "Cost": "Цена",
    "Auto-purchase": "Автопокупка",
    # --- Settings page ------------------------------------------------------------
    "Reset settings": "Сбросить настройки",
    "Reset all": "Сбросить всё",
    "Automation": "Автоматизация",
    "Automate item actions": "Действия с предметами",
    "Automate shops": "Магазины",
    "Automate marketplace purchases": "Покупки на рынке",
    "Dismiss routine game popups automatically": "Закрывать обычные окна игры",
    "Unknown or interactive popups without a verified handler still pause automation.": (
        "Неизвестные или интерактивные окна без проверенного обработчика "
        "по-прежнему ставят автоматизацию на паузу."
    ),
    "Advanced automation timing": "Расширенные задержки автоматизации",
    "Idle polling (seconds)": "Опрос в режиме ожидания (секунды)",
    "Active polling interval (seconds)": "Интервал опроса во время работы (секунды)",
    "Item delay minimum (seconds)": "Минимальная задержка между действиями (секунды)",
    "Item delay maximum (seconds)": "Максимальная задержка между действиями (секунды)",
    "Crate delay minimum (seconds)": "Минимальная задержка между ящиками (секунды)",
    "Crate delay maximum (seconds)": "Максимальная задержка между ящиками (секунды)",
    "Board behavior": "Поведение на поле",
    "Automatically pop stored items": "Лопать пузыри с предметами",
    "Automatically claim supply crates": "Открывать ящики снабжения",
    "Skip timers when the game offers it for free": "Бесплатно пропускать таймеры",
    "Claim Discovery Book rewards": "Кристаллы из Discovery Book",
    "Buy an extra worker for crystals when workers run short": "Докупать рабочего за кристаллы",
    "Crystals to keep after buying a worker": "Оставлять кристаллов после покупки",
    "The worker lasts 14 days. The bot holds at most one bought worker at a time.": (
        "Рабочий даётся на 14 дней. Бот держит не больше одного купленного рабочего."
    ),
    "Expand farm land automatically": "Покупать новую землю",
    "Maximum coins per expansion": "Максимум монет за одно расширение",
    "Zero allows only expansions that cost no coins.": (
        "Ноль разрешает только расширения, которые не стоят монет."
    ),
    "Maximum crystals per expansion": "Максимум кристаллов за одно расширение",
    "Zero allows only expansions that cost no crystals.": (
        "Ноль разрешает только расширения, которые не стоят кристаллов."
    ),
    "Advanced board planning": "Расширенное планирование поля",
    "Merge-space reserve": "Запас свободных клеток для объединения",
    "Emergency merge-3 maximum tier": "Максимальный уровень для экстренного объединения по 3",
    "Zero disables emergency merge-3. Explicit item merge-3 policies are unaffected.": (
        "Ноль отключает экстренное объединение по 3. Явные правила объединения "
        "по 3 для предметов не затрагиваются."
    ),
    "Fallback producer open cells": "Свободных клеток для сбора урожая (резерв)",
    "Obstacle top priority": "Главный приоритет препятствий",
    "Fixed obstacles are always cleared before movable ones. This picks which "
    "attribute is checked next; the others still apply, in their usual order, "
    "as tiebreakers.": (
        "Неподвижные препятствия всегда расчищаются раньше подвижных. Этот "
        "параметр выбирает, какой признак проверяется следующим; остальные "
        "по-прежнему учитываются в обычном порядке при равенстве."
    ),
    "Resource safeguards": "Защита ресурсов",
    "Allow obstacle energy spending": "Разрешить тратить энергию на препятствия",
    "Building repairs": "Ремонт зданий",
    "Preserve resources for building repairs": "Сохранять ресурсы для ремонта зданий",
    "Advanced repair priorities": "Расширенные приоритеты ремонта",
    "Farm visits and visitors": "Поездки на фермы и гости",
    "Visit other farms automatically": "Автоматически ездить на другие фермы",
    "Claim rewards left by visitors": "Забирать награды, оставленные гостями",
    "Claims visitor-assisted tiles and unclaimed likes on your own farm.": (
        "Забирает награды с клеток, где помогли гости, и несобранные лайки на вашей ферме."
    ),
    "Event islands": "Острова событий",
    "Automate event islands": "Острова событий",
    "Enable newly supported events by default": (
        "Включать новые поддерживаемые события по умолчанию"
    ),
    "Automatically claim event rewards": "Забирать награды событий",
    "Minimum energy before visiting": "Минимум энергии для поездки",
    "Energy check visit (minutes)": "Контрольная поездка за энергией (минуты)",
    "Visits the island when it hasn't been visited for this long, even below the "
    "energy minimum. The game only refreshes event energy after an island visit. "
    "Zero turns this off.": (
        "Посещает остров, если его не посещали столько времени, даже если энергии "
        "меньше минимума. Игра обновляет энергию события только после посещения "
        "острова. Ноль отключает."
    ),
    "Event item merging and interaction behavior is configured in Items.": (
        "Объединение предметов событий и взаимодействие с ними настраиваются в разделе «Предметы»."
    ),
    "Notifications": "Уведомления",
    "Check for application updates": "Проверять обновления приложения",
    "Checks the public GitHub release page once when the application starts.": (
        "Один раз при запуске проверяет страницу релизов на GitHub."
    ),
    "Optional Discord webhook URL": "Адрес вебхука Discord (необязательно)",
    "Discord webhook": "Вебхук Discord",
    "Webhook notification profile": "Профиль уведомлений вебхука",
    "Notification detail": "Подробность уведомлений",
    "Include activity charts": "Добавлять графики активности",
    "Include game screenshots": "Добавлять снимки экрана игры",
    "Add a Discord webhook to configure notification delivery.": (
        "Добавьте вебхук Discord, чтобы настроить отправку уведомлений."
    ),
    "Advanced notification timing": "Расширенные интервалы уведомлений",
    "Status update interval (seconds)": "Интервал обновления состояния (секунды)",
    "Summary interval (seconds)": "Интервал сводки (секунды)",
    "Startup and shutdown": "Запуск и завершение",
    "Keyboard shortcuts": "Горячие клавиши",
    "Start / stop": "Старт / стоп",
    "Pause / resume": "Пауза / продолжить",
    "Quit application": "Выйти из приложения",
    "Appearance": "Внешний вид",
    "Theme": "Тема",
    "Advanced window behavior": "Расширенное поведение окон",
    "Overlay click-through while inactive": "Мини-панель пропускает клики, когда неактивна",
    "Dashboard inactive opacity": "Прозрачность панели в фоне",
    "Dashboard focused opacity": "Прозрачность активной панели",
    "Overlay inactive opacity": "Прозрачность мини-панели в фоне",
    "Overlay focused opacity": "Прозрачность активной мини-панели",
    "Minimum energy reserve": "Неприкосновенный запас энергии",
    "Minimum train-ticket reserve": "Неприкосновенный запас билетов на поезд",
    "Minimum coin reserve": "Неприкосновенный запас монет",
    "Minimum crystal reserve": "Неприкосновенный запас кристаллов",
    "Zero means no balance is reserved.": "Ноль означает, что ничего не откладывается.",
    "Prioritize shops over other repairs": "Ремонтировать магазины раньше остального",
    "Prioritize cheaper repairs": "Сначала более дешёвый ремонт",
    "Prioritize obstacles with needed repair materials": (
        "Сначала препятствия, дающие нужные для ремонта материалы"
    ),
    "Start each bot run paused": "Запускать бота на паузе",
    "Start minimized to tray": "Запускать свёрнутым в трей",
    "Start bot with application": "Запускать бота вместе с приложением",
    "Close window to tray": "Закрывать окно в трей",
    "Dashboard always on top": "Панель поверх всех окон",
    "Overlay always on top": "Мини-панель поверх всех окон",
    "Already started": "Уже начатые",
    "Lower tier": "Более низкий уровень",
    "Nearer completion": "Ближе к завершению",
    "Lower on the board": "Ниже на поле",
    "Balanced": "Сбалансированный",
    "Minimal": "Минимальный",
    "Detailed": "Подробный",
    "System default": "Как в системе",
    "Dark": "Тёмная",
    "Light": "Светлая",
    # --- Shops page -------------------------------------------------------------------
    "Shop ingredient reserves": "Запас ингредиентов для магазинов",
    "Keep at least this many of each ingredient after starting a shop order.": (
        "Оставлять не меньше стольких единиц каждого ингредиента после начала заказа."
    ),
    "Default reserve": "Запас по умолчанию",
    "Configure every discovered shop and recipe independently.": (
        "Настройте каждый найденный магазин и рецепт отдельно."
    ),
    "Reset shop policies": "Сбросить правила магазинов",
    "Ingredient reserves": "Запас ингредиентов",
    "Loading shops…": "Загрузка магазинов…",
    "Preparing locally cached shops, recipes, and controls.": (
        "Подготовка сохранённых магазинов, рецептов и элементов управления."
    ),
    "Shop and recipe policies": "Правила магазинов и рецептов",
    "Search shops and recipes…": "Поиск магазинов и рецептов…",
    "Search shops and recipes": "Поиск магазинов и рецептов",
    "shop and recipe groups": "группы магазинов и рецептов",
    "No shops or recipes have been discovered yet": "Магазины и рецепты пока не найдены",
    "No recipe ingredients have been discovered.": "Ингредиенты рецептов не найдены.",
    "Shop / recipe": "Магазин / рецепт",
    "Recipe": "Рецепт",
    # --- Statistics page ----------------------------------------------------------------
    "Current session": "Текущий сеанс",
    "Last 24 hours": "Последние 24 часа",
    "Last 7 days": "Последние 7 дней",
    "Last 30 days": "Последние 30 дней",
    "All time": "За всё время",
    "Activity and reliability trend": "Динамика активности и надёжности",
    "Review persistent automation activity and reliability.": (
        "Сохранённая статистика активности и надёжности автоматизации."
    ),
    "Statistics time range": "Период статистики",
    "Export": "Экспорт",
    "Reset statistics": "Сбросить статистику",
    "Range": "Период",
    "Item actions": "Действия с предметами",
    "Tile interactions": "Взаимодействия с клетками",
    "Workflows": "Сценарии",
    "Reliability events": "События надёжности",
    "Statistics breakdown": "Подробная статистика",
    "Statistics have not been loaded.": "Статистика ещё не загружена.",
    "No activity in this range": "За этот период нет активности",
    "Activity trend": "Динамика активности",
    "Activity": "Активность",
    "Metric": "Показатель",
    "Breakdown": "Разбивка",
    "Value": "Значение",
    "Statistics are unavailable.": "Статистика недоступна.",
    "one hour": "один час",
    "one day": "один день",
    "a proportional time span": "пропорциональный отрезок времени",
    "an hour or a proportional time span": "час или пропорциональный отрезок времени",
}

# ---------------------------------------------------------------------------
# Phrases with variable parts. "{}" is the variable part; in the Russian text
# {0}, {1}… refer to the variable parts in order.
# ---------------------------------------------------------------------------

TEMPLATES: dict[str, str] = {
    "{}. Global hotkey: {}": "{0}. Глобальная клавиша: {1}",
    "{}. No global hotkey.": "{0}. Глобальная клавиша не задана.",
    "Set displayed {}": "Задать для показанных: {0}",
    "Enable or disable {} for rows displayed by the current filter": (
        "Включить или выключить «{0}» для строк, показанных текущим фильтром"
    ),
    "Collapse all {}": "Свернуть все {0}",
    "Expand all {}": "Развернуть все {0}",
    "{} ready · {}": "{0} готов · {1}",
    "{} ready": "{0} готов",
    "Scene {} ready": "Сцена {0} готова",
    "Invalid global hotkey configuration: {}": "Неверная настройка глобальных клавиш: {0}",
    "Could not save settings: {}": "Не удалось сохранить настройки: {0}",
    "Could not start statistics collection: {}": "Не удалось начать сбор статистики: {0}",
    "Could not finish statistics collection: {}": ("Не удалось завершить сбор статистики: {0}"),
    "You have version {}.": "У вас версия {0}.",
    "Permanently delete the compiled catalog, extracted icons, and downloaded game "
    "atlases?\n\nCatalog: {}\nAtlases: {}\n\nSynchronize game data and assets "
    "afterward to rebuild them.": (
        "Безвозвратно удалить собранный каталог, извлечённые значки и скачанные "
        "атласы игры?\n\nКаталог: {0}\nАтласы: {1}\n\nПосле этого синхронизируйте "
        "данные и ресурсы игры, чтобы собрать их заново."
    ),
    "Farm Merge Valet {} is available": "Доступна версия Farm Merge Valet {0}",
    "Farm Merge Valet {} is available.": "Доступна версия Farm Merge Valet {0}.",
    "You have version {}. These notes cover every newer release.": (
        "У вас версия {0}. Здесь описаны все более новые версии."
    ),
    " Version {} is available.": " Доступна версия {0}.",
    "No published release notes were found for version {}. See the [releases page]({}).": (
        "Для версии {0} не найден список изменений. Смотрите [страницу релизов]({1})."
    ),
    "What's new in Farm Merge Valet {}": "Что нового в Farm Merge Valet {0}",
    "Release notes could not be loaded: {}": "Не удалось загрузить список изменений: {0}",
    "Exported to {}": "Экспортировано в {0}",
    "Could not reset settings: {}": "Не удалось сбросить настройки: {0}",
    "Invalid: {}": "Ошибка: {0}",
    "Choose {}": "Выбрать: {0}",
    "Needs {} items": "Нужно предметов: {0}",
    "Needs {}": "Нужно: {0}",
    "{}: preserve repair materials for all buildings": (
        "{0}: сохранять материалы для ремонта всех зданий"
    ),
    "{}: preserve repair materials": "{0}: сохранять материалы для ремонта",
    "{}, Tier {}\n{}": "{0}, уровень {1}\n{2}",
    "{}, Tier {}": "{0}, уровень {1}",
    "{}\nGame ID: {}": "{0}\nИгровой ID: {1}",
    "Edit minimum copies to keep for {}": "Изменить, сколько оставлять: {0}",
    "Set minimum copies to keep before removal (currently {})": (
        "Сколько оставлять перед удалением (сейчас {0})"
    ),
    "Set minimum copies to keep (currently {})": "Сколько оставлять (сейчас {0})",
    "{}: copies to keep before removing excess": ("{0}: сколько оставлять перед удалением лишнего"),
    "{}: all available card tiers are already applied": (
        "{0}: все доступные уровни карты уже применены"
    ),
    "{}: this card tier or a higher tier is already applied": (
        "{0}: этот или более высокий уровень карты уже применён"
    ),
    "{} Upgrade Cards": "Карты улучшений: {0}",
    "{}: remove for all tiers": "{0}: удалять на всех уровнях",
    "{}: remove": "{0}: удалять",
    "{}: connect the game to read applied upgrade tiers": (
        "{0}: подключите игру, чтобы узнать применённые уровни улучшений"
    ),
    "{}: connect the game to read this upgrade tier's state": (
        "{0}: подключите игру, чтобы узнать состояние этого уровня улучшения"
    ),
    "Upgrade cards targeting {}. Each child configures one card tier.": (
        "Карты улучшений для «{0}». Каждая строка ниже настраивает один уровень карты."
    ),
    "Tier {} {}": "Уровень {0} {1}",
    "Tier {}": "Уровень {0}",
    "{}: auto-purchase for all offers": "{0}: автопокупка для всех предложений",
    "{}: auto-purchase": "{0}: автопокупка",
    "{}\nRepresentative: {}": "{0}\nПример: {1}",
    "{} global hotkey": "Глобальная клавиша: {0}",
    "{} {} Shop": "Магазин {0} {1}",
    "{}: use default reserve": "{0}: запас по умолчанию",
    "{}: ingredient reserve": "{0}: запас ингредиента",
    "{}: enabled": "{0}: включено",
    "{}: {} for all tiers": "{0}: {1} для всех уровней",
    "{}\nNot included in the summary cards above.": ("{0}\nНе входит в итоговые карточки выше."),
    "{} activity events and {} reliability events": (
        "Событий активности: {0}, событий надёжности: {1}"
    ),
    "Each bar: {}": "Каждый столбец: {0}",
    "{} aggregate breakdowns": "Сводных разбивок: {0}",
    "{}h {}m": "{0} ч {1} мин",
    "{} - {}\nActivity: {}\nReliability: {}": ("{0} - {1}\nАктивность: {2}\nНадёжность: {3}"),
    "Game data and assets synchronized · Catalog entries: {} · {}": (
        "Данные и ресурсы игры синхронизированы · Записей в каталоге: {0} · {1}"
    ),
    "Game catalog ready · Entries: {} · Icons synchronized": (
        "Каталог игры готов · Записей: {0} · Значки синхронизированы"
    ),
    "Upgrade targets: {}": "Цели улучшений: {0}",
    "Catalog ready · {} entries · Synchronizing icons…": (
        "Каталог готов · записей: {0} · Синхронизация значков…"
    ),
    "Catalog ready · Icons were not synchronized: {}": (
        "Каталог готов · Значки не синхронизированы: {0}"
    ),
    "The game catalog did not become available. Keep the managed game open and "
    "finish any sign-in or loading steps, then try again.{}": (
        "Каталог игры так и не стал доступен. Не закрывайте игру в управляемом "
        "браузере, завершите вход и загрузку, затем попробуйте снова.{0}"
    ),
    " Last result: {}": " Последний результат: {0}",
    "Could not register global hotkeys: {}": "Не удалось назначить глобальные клавиши: {0}",
    "Could not read statistics: {}": "Не удалось прочитать статистику: {0}",
    "Could not export statistics: {}": "Не удалось экспортировать статистику: {0}",
    "Could not reset statistics: {}": "Не удалось сбросить статистику: {0}",
    "Managed browser startup failed: {}": "Не удалось запустить управляемый браузер: {0}",
    "Automation worker stopped unexpectedly: {}": ("Автоматизация неожиданно остановилась: {0}"),
    "{}\n\nReset to safe defaults? The existing file will not be overwritten "
    "unless you choose Reset.": (
        "{0}\n\nВернуть безопасные значения по умолчанию? Текущий файл не будет "
        "перезаписан, пока вы не выберете «Сбросить»."
    ),
}


def _compile_template(template: str) -> re.Pattern[str]:
    parts = template.split("{}")
    return re.compile("^" + "(.+?)".join(re.escape(part) for part in parts) + "$", re.DOTALL)


# Longer templates first so the most specific one wins.
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (_compile_template(english), russian)
    for english, russian in sorted(TEMPLATES.items(), key=lambda kv: -len(kv[0]))
]
_RUSSIAN_VALUES = frozenset(EXACT.values())


def translate(text: str) -> str:
    """Return the Russian version of an interface string, or the string itself."""
    if not text or not isinstance(text, str):
        return text
    found = EXACT.get(text)
    if found is not None:
        return found
    if text in _RUSSIAN_VALUES:
        return text
    stripped = text.strip()
    if stripped != text and stripped:
        inner = translate(stripped)
        if inner != stripped:
            start = text.index(stripped)
            return text[:start] + inner + text[start + len(stripped) :]
    for pattern, russian in _PATTERNS:
        match = pattern.match(text)
        if match:
            return russian.format(*(translate(group) for group in match.groups()))
    if "\n" in text:
        lines = text.split("\n")
        translated = [translate(line) for line in lines]
        if translated != lines:
            return "\n".join(translated)
    return text


# ---------------------------------------------------------------------------
# Qt integration
# ---------------------------------------------------------------------------

_installed = False


# Short column titles for the policy tables' checkbox headers, where the long
# interface strings would be cut off.
_HEADER_LABELS = {
    "Enabled": "Включено",
    "Merge": "Объединять",
    "Merge 5": "По 5",
    "Force lucky": "Удачное",
    "Interact": "Нажимать",
    "Remove": "Убирать",
    "Repair": "Чинить",
    "Auto-purchase": "Покупать",
}


def is_installed() -> bool:
    return _installed


def header_label(text: str) -> str:
    """Column title as shown: short Russian when the translation is active."""
    if not _installed:
        return text
    return _HEADER_LABELS.get(text) or translate(text)


def _wrap(cls: type, name: str, text_positions: tuple[int, ...] = (0,)) -> None:
    original: Callable[..., object] = getattr(cls, name)

    def wrapper(self: object, *args: object, **kwargs: object) -> object:
        if args:
            values = list(args)
            for position in text_positions:
                if position < len(values) and isinstance(text := values[position], str):
                    values[position] = translate(text)
            args = tuple(values)
        return original(self, *args, **kwargs)

    wrapper.__name__ = name
    setattr(cls, name, wrapper)


def _wrap_static(cls: type, name: str, text_positions: tuple[int, ...]) -> None:
    original: Callable[..., object] = getattr(cls, name)

    def wrapper(*args: object, **kwargs: object) -> object:
        values = list(args)
        for position in text_positions:
            if position < len(values) and isinstance(text := values[position], str):
                values[position] = translate(text)
        return original(*values, **kwargs)

    wrapper.__name__ = name
    setattr(cls, name, staticmethod(wrapper))


def _wrap_combo_add_item() -> None:
    """Translate the label of QComboBox.addItem, never its data value."""
    original: Callable[..., object] = QComboBox.addItem

    def add_item(self: QComboBox, *args: object, **kwargs: object) -> object:
        values = list(args)
        # addItem(text, data) or addItem(icon, text, data): the label is the
        # first string argument; the data value that may follow is untouched.
        label_position = 0 if values and isinstance(values[0], str) else 1
        if label_position < len(values) and isinstance(label := values[label_position], str):
            values[label_position] = translate(label)
        return original(self, *values, **kwargs)

    add_item.__name__ = "addItem"
    QComboBox.addItem = add_item  # type: ignore[method-assign,assignment]


def _patch_setters() -> None:
    _wrap(QLabel, "setText")
    _wrap(QAbstractButton, "setText")
    _wrap(QWidget, "setToolTip")
    _wrap(QWidget, "setWindowTitle")
    _wrap(QWidget, "setAccessibleName")
    _wrap(QLineEdit, "setPlaceholderText")
    _wrap(QPlainTextEdit, "setPlaceholderText")
    _wrap(QTextEdit, "setPlaceholderText")
    _wrap(QGroupBox, "setTitle")
    _wrap(QAction, "setText")
    _wrap(QAction, "setToolTip")
    _wrap(QMenu, "setTitle")
    _wrap(QSystemTrayIcon, "setToolTip")
    _wrap(QTreeWidgetItem, "setText", (1,))
    _wrap(QTreeWidgetItem, "setToolTip", (1,))
    _wrap(QListWidgetItem, "setText")
    _wrap(QListWidgetItem, "setToolTip")
    _wrap_combo_add_item()
    _wrap(QComboBox, "setItemText", (1,))
    _wrap(QTabWidget, "setTabText", (1,))
    _wrap(QTabWidget, "setTabToolTip", (1,))
    _wrap(QMessageBox, "setText")
    _wrap(QMessageBox, "setInformativeText")
    for name in ("critical", "warning", "information", "question"):
        _wrap_static(QMessageBox, name, (1, 2))


def _set_if_changed(getter: Callable[[], str], setter: Callable[[str], object]) -> None:
    try:
        current = getter()
    except RuntimeError:
        return
    if current:
        translated = translate(current)
        if translated != current:
            setter(translated)


def _translate_tree_item(item: QTreeWidgetItem) -> None:
    for column in range(item.columnCount()):
        text = item.text(column)
        if text and (translated := translate(text)) != text:
            item.setText(column, translated)
        tip = item.toolTip(column)
        if tip and (translated := translate(tip)) != tip:
            item.setToolTip(column, translated)


def _translate_tree_widget(tree: QTreeWidget) -> None:
    blocked = tree.blockSignals(True)
    try:
        header = tree.headerItem()
        if header is not None:
            _translate_tree_item(header)
        iterator = QTreeWidgetItemIterator(tree)
        visited = 0
        while iterator.value() is not None and visited < 20_000:
            _translate_tree_item(iterator.value())
            visited += 1
            iterator += 1
    finally:
        tree.blockSignals(blocked)


def _translate_widget(widget: QWidget) -> None:
    if widget.isWindow():
        _set_if_changed(widget.windowTitle, widget.setWindowTitle)
    _set_if_changed(widget.toolTip, widget.setToolTip)
    if isinstance(widget, QLabel):
        _set_if_changed(widget.text, widget.setText)
    elif isinstance(widget, QAbstractButton):
        _set_if_changed(widget.text, widget.setText)
    elif isinstance(widget, QGroupBox):
        _set_if_changed(widget.title, widget.setTitle)
    elif isinstance(widget, QLineEdit):
        _set_if_changed(widget.placeholderText, widget.setPlaceholderText)
    elif isinstance(widget, (QPlainTextEdit, QTextEdit)):
        _set_if_changed(widget.placeholderText, widget.setPlaceholderText)
    elif isinstance(widget, QComboBox):
        blocked = widget.blockSignals(True)
        try:
            combo = widget
            for index in range(combo.count()):
                _set_if_changed(partial(combo.itemText, index), partial(combo.setItemText, index))
        finally:
            widget.blockSignals(blocked)
    elif isinstance(widget, QTabWidget):
        tabs = widget
        for index in range(tabs.count()):
            _set_if_changed(partial(tabs.tabText, index), partial(tabs.setTabText, index))
    elif isinstance(widget, QTreeWidget):
        _translate_tree_widget(widget)
    elif isinstance(widget, QTableWidget):
        blocked = widget.blockSignals(True)
        try:
            for column in range(widget.columnCount()):
                item = widget.horizontalHeaderItem(column)
                if item is not None:
                    _set_if_changed(item.text, item.setText)
            for row in range(min(widget.rowCount(), 5_000)):
                for column in range(widget.columnCount()):
                    item = widget.item(row, column)
                    if item is not None:
                        _set_if_changed(item.text, item.setText)
        finally:
            widget.blockSignals(blocked)
    elif isinstance(widget, QListWidget):
        blocked = widget.blockSignals(True)
        try:
            for row in range(widget.count()):
                list_item = widget.item(row)
                if list_item is None:
                    continue
                _set_if_changed(list_item.text, list_item.setText)
                _set_if_changed(list_item.toolTip, list_item.setToolTip)
        finally:
            widget.blockSignals(blocked)
    for action in widget.actions():
        _set_if_changed(action.text, action.setText)
        _set_if_changed(action.toolTip, action.setToolTip)


def translate_window(window: QWidget) -> None:
    """Translate a window and every widget inside it."""
    try:
        _translate_widget(window)
        for child in window.findChildren(QWidget):
            _translate_widget(child)
    except RuntimeError:
        # A widget was deleted while it was being walked; the next pass catches up.
        pass


class _WindowTranslator(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__(app)
        self._timer = QTimer(self)
        self._timer.setInterval(1500)
        self._timer.timeout.connect(self._translate_visible_windows)
        self._timer.start()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Show and isinstance(watched, QWidget) and watched.isWindow():
            translate_window(watched)
        return False

    def _translate_visible_windows(self) -> None:
        for window in QApplication.topLevelWidgets():
            if window.isVisible():
                translate_window(window)


def install_russian(app: QApplication) -> bool:
    """Translate the interface into Russian unless ``FMV_LANG=en`` is set."""
    global _installed
    if _installed:
        return True
    if os.environ.get("FMV_LANG", "ru").strip().lower().startswith("en"):
        return False
    qt_translator = QTranslator(app)
    if qt_translator.load(
        "qtbase_ru", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    ):
        app.installTranslator(qt_translator)
    _patch_setters()
    translator = _WindowTranslator(app)
    app.installEventFilter(translator)
    app.setProperty("fmvRussianTranslator", True)
    _installed = True
    return True
