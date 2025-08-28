# -*- coding: utf-8 -*-

from telebot import TeleBot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, User, WebAppInfo
from config import MAP_URL, FINAL_STAGE_TRAINING


MAIN_MENU = "/main - Главное меню"


def add_comm_main_menu(txt: str, with_button=True):
    """Add main menu button to text"""
    if with_button:
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(InlineKeyboardButton(
            "🏠 Главное меню", callback_data="main_menu"))
        return txt + "\n" + MAIN_MENU, markup
    else:
        return txt + "\n" + MAIN_MENU


def main_menu_keyboard(bot: TeleBot, user_tg: User, chat_id):
    from utils.api import get_training_stage

    # storage = UserStorage(bot, user_tg.id, chat_id)
    # training_stage = storage.get_data("training_stage")

    training_stage = get_training_stage(bot, user_tg, chat_id)

    if training_stage < FINAL_STAGE_TRAINING:
        return training_keyboard(user_tg, training_stage)

    markup = InlineKeyboardMarkup(row_width=1)

    map_url_with_user = MAP_URL
    # map_url_with_user = f"{MAP_URL}?uid={user_tg.id}&nts=1"
    markup.add(InlineKeyboardButton("Открыть карту 🌍",
               web_app=WebAppInfo(url=map_url_with_user)))

    markup.add(InlineKeyboardButton("Мои локации📍", callback_data="locations"))

    markup.add(InlineKeyboardButton("Мои группы 🤝", callback_data="my_groups"))

    markup.add(InlineKeyboardButton(
        "Присоединиться к группе 🔑", callback_data="join_group"))

    markup.add(InlineKeyboardButton(
        "Главное меню 🏠", callback_data="main_menu"))

    return markup


def training_keyboard(user_tg: User, training_stage: int):

    markup = InlineKeyboardMarkup(row_width=1)

    if training_stage == 0:
        markup.add(
            InlineKeyboardButton(
                "Начать обучение🤓", callback_data="training_start_map"
            )
        )
        return markup

    # Стадия 1 Открыть карту
    if training_stage == 1:
        map_url_with_user = MAP_URL
        # if training_stage == 0:
        #     map_url_with_user = f"{MAP_URL}?uid={user_tg.id}&nts=1"

        markup.add(
            InlineKeyboardButton("🌍 Открой карту, ШАГ 1 🤓",
                                 web_app=WebAppInfo(url=map_url_with_user))
        )

        markup.add(
            InlineKeyboardButton(
                "📍Научись добавлять локации, ШАГ 2 🤓",
                callback_data="training_add_location",
            )
        )
        return markup

        # Стадия 1 Добавить локацию
    if training_stage == 2:
        markup.add(
            InlineKeyboardButton(
                "Добавить локацию 📍, ШАГ 2", callback_data="add_location"
            )
        )

    if training_stage == 3:
        markup.add(
            InlineKeyboardButton(
                "📝Список моих локаций, ШАГ 3 🤓",
                callback_data="training_list_locations",
            )
        )
        return markup

    # Стадия 2 и выше: Удалить локацию
    if training_stage == 4:
        markup.add(InlineKeyboardButton(
            "Мои локации", callback_data="locations"))

    return markup


def add_another_location(user_tg):

    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("Добавить локацию 📍",
                             callback_data="add_location")
    )

    markup.add(InlineKeyboardButton(
        "Список моих точек 📝", callback_data="list_locations"))

    markup.add(InlineKeyboardButton(
        "Открыть карту 🌍", web_app=WebAppInfo(url=MAP_URL)))

    markup.add(InlineKeyboardButton(
        "Главное меню 🏠", callback_data="main_menu"))

    return markup


def admin_menu_keyboard():
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton("Администратор групп",
                             callback_data="admin_groups"),
    )

    return markup


def location_action_keyboard(location_id: str = None):
    markup = InlineKeyboardMarkup(row_width=1)
    if location_id:
        markup.add(
            InlineKeyboardButton(
                "✏️ Редактировать", callback_data=f"edit_location_{location_id}"
            ),
            InlineKeyboardButton(
                "🗑️ Удалить локацию", callback_data=f"delete_location_{location_id}"
            )
        )
    else:
        markup.add(
            InlineKeyboardButton(
                "Список моих локаций 📝", callback_data="list_locations"
            ),
            InlineKeyboardButton("Добавить локацию📍",
                                 callback_data="add_location"),
            InlineKeyboardButton("Главное меню 🏠", callback_data="main_menu"),
        )
    return markup


def edit_location_keyboard(location_id: str):
    """Клавиатура для редактирования локации"""
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton(
            "📝 Изменить описание", callback_data=f"edit_description_{location_id}"
        ),
        InlineKeyboardButton(
            "📍 Изменить позицию", callback_data=f"edit_position_{location_id}"
        ),
        InlineKeyboardButton(
            "🏷️ Изменить теги", callback_data=f"edit_tags_{location_id}"
        ),
        InlineKeyboardButton(
            "🔙 Назад к локации", callback_data=f"back_to_location_{location_id}"
        )
    )
    return markup


def edit_cancel_keyboard(location_id=None):
    """Клавиатура для отмены редактирования"""
    markup = InlineKeyboardMarkup(row_width=1)

    if location_id:
        # Если передан location_id, добавляем его в callback_data
        markup.add(
            InlineKeyboardButton("❌ Отменить редактирование",
                                 callback_data=f"cancel_edit_{location_id}")
        )
    else:
        # Для обратной совместимости
        markup.add(
            InlineKeyboardButton("❌ Отменить редактирование",
                                 callback_data="cancel_edit")
        )

    return markup


def admin_groups_keyboard():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📋 Список моих групп",
                             callback_data="list_managed_groups"),
        InlineKeyboardButton("➕ Добавить новую группу",
                             callback_data="add_manage_group"),
    )
    markup.add(
        InlineKeyboardButton("👥 Управление участниками",
                             callback_data="manage_members"),
        InlineKeyboardButton("🔑 Показать все токены",
                             callback_data="show_all_tokens"),
    )
    markup.add(
        InlineKeyboardButton("🔙 Назад", callback_data="main_menu")
    )
    return markup


def user_groups_keyboard(group_id: str):
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(
            "Выйти из группы",
            callback_data=f"leave_group_{group_id}",
        )
    )
    return markup


def delete_group_button(group_id: str):
    markup = InlineKeyboardMarkup()
    markup.add(
        InlineKeyboardButton(
            "Удалить группу", callback_data=f"delete_group_{group_id}")
    )
    return markup


def tag_selection_keyboard(selected_tags=None, all_tags=None, show_skip=True):
    """Клавиатура для выбора тегов"""
    if selected_tags is None:
        selected_tags = []
    if all_tags is None:
        all_tags = []

    markup = InlineKeyboardMarkup(row_width=2)

    # Добавляем кнопки для каждого тега
    for tag in all_tags:
        tag_id = tag['id']
        tag_name = tag['name']
        tag_color = tag.get('color', '#666666')

        # Определяем, выбран ли тег
        is_selected = tag_id in selected_tags
        button_text = f"{'✅' if is_selected else '⬜'} {tag_name}"

        # Создаем callback_data для переключения тега
        callback_data = f"toggle_tag_{tag_id}"

        markup.add(InlineKeyboardButton(
            button_text, callback_data=callback_data))

        # Кнопки управления в одной строке
    if show_skip:
        markup.add(
            InlineKeyboardButton("✅ Готово", callback_data="tags_done"),
            InlineKeyboardButton("❌ Пропустить", callback_data="tags_skip")
        )
    else:
        markup.add(InlineKeyboardButton("✅ Готово", callback_data="tags_done"))

    return markup


def tag_management_keyboard():
    """Клавиатура для управления тегами"""
    markup = InlineKeyboardMarkup(row_width=2)

    markup.add(
        InlineKeyboardButton("➕ Добавить тег", callback_data="add_tag"),
        InlineKeyboardButton("🏷️ Мои теги", callback_data="list_tags")
    )

    markup.add(InlineKeyboardButton("🔙 Назад", callback_data="back_to_main"))

    return markup
