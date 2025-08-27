# -*- coding: utf-8 -*-

from telebot import TeleBot
from telebot.types import CallbackQuery, Message
import logging
from config import BOT_NAME
from utils.api import api_get, api_post, api_delete, handle_api_error
from utils.states import AddGroupState, JoinGroupState
from keyboards.inline import (
    admin_groups_keyboard,
    user_groups_keyboard,
    delete_group_button,
    MAIN_MENU,
    add_comm_main_menu,
)

logger = logging.getLogger(__name__)


def is_admin_user(username: str) -> bool:
    """Check if user is an admin (can create/manage groups)"""
    admin_usernames = ["kvendingoldo", "tatarikov"]
    return username in admin_usernames if username else False


def register_handlers(bot: TeleBot):

    @bot.callback_query_handler(func=lambda call: call.data == "my_groups")
    def show_user_groups(call: CallbackQuery):
        bot.answer_callback_query(call.id)
        result, e = api_get(f"user/{call.from_user.id}/groups")
        if e:
            handle_api_error(bot, call.message.chat.id,
                             call.message.message_id)
            return
        groups = result["data"]
        if not groups:
            bot.edit_message_text(
                add_comm_main_menu(
                    """🤔Вы не участвуете ни в одной группе.\nПопросите токен для вступления у администратора группы.🔑"""
                ),
                call.message.chat.id,
                call.message.message_id,
            )
            return

        bot.edit_message_text(
            "Ваши группы:", call.message.chat.id, call.message.message_id
        )
        for group in groups:
            bot.send_message(
                call.message.chat.id,
                f"📌 Группа: <b>{group['title']}</b>",
                # TODO сделать ссылку на карту группы
                # LinkGroup = f'{API_URL}/{group["id"]}'
                # f"📌 Группа: <b>{group['title']}</b>\n 🗺️ карта группы: {LinkGroup}"
                reply_markup=user_groups_keyboard(group["id"]),
            )
        bot.send_message(call.message.chat.id, MAIN_MENU)

    @bot.callback_query_handler(func=lambda call: call.data == "join_group")
    def join_group_prompt(call: CallbackQuery):
        """Prompt user to enter join token"""
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            "Введите токен для вступления в группу:",
            call.message.chat.id,
            call.message.message_id,
        )
        bot.set_state(call.from_user.id, JoinGroupState.token,
                      call.message.chat.id)

    @bot.message_handler(state=JoinGroupState.token)
    def receive_join_token(message: Message):
        """Handle join token input"""
        join_token = message.text.strip().upper()  # Convert to uppercase for consistency

        payload = {"telegram_id": message.from_user.id,
                   "join_token": join_token}

        result, e = api_post("group/join-by-token", payload)

        if e:
            handle_api_error(bot, message.chat.id)
            bot.delete_state(message.from_user.id, message.chat.id)
            return

        msg = result.get("message", "Не удалось присоединиться к группе.")
        bot.send_message(message.chat.id, add_comm_main_menu(msg))
        bot.delete_state(message.from_user.id, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("leave_group_"))
    def leave_group(call: CallbackQuery):
        bot.answer_callback_query(call.id)
        group_id = call.data.split("_")[-1]

        result, e = api_delete(
            f"group/{group_id}/leave", {"telegram_id": call.from_user.id}
        )

        if e:
            handle_api_error(bot, call.message.chat.id,
                             call.message.message_id)
            return

        msg = result.get("message", "Ошибка при выходе из группы.")
        bot.edit_message_text(
            add_comm_main_menu(
                msg), call.message.chat.id, call.message.message_id
        )

    @bot.callback_query_handler(func=lambda call: call.data == "admin_groups")
    def admin_menu(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        # Check if user is admin
        if not is_admin_user(call.from_user.username):
            bot.edit_message_text(
                add_comm_main_menu(
                    "У вас нет прав для управления группами. Обратитесь к администратору."),
                call.message.chat.id,
                call.message.message_id,
            )
            return

        markup = admin_groups_keyboard()
        bot.edit_message_text(
            "Выберите действие:",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
        )

    @bot.callback_query_handler(func=lambda call: call.data == "list_managed_groups")
    def list_managed_groups(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        # Check if user is admin
        if not is_admin_user(call.from_user.username):
            bot.edit_message_text(
                add_comm_main_menu(
                    "У вас нет прав для управления группами. Обратитесь к администратору."),
                call.message.chat.id,
                call.message.message_id,
            )
            return

        result, e = api_get(f"user/{call.from_user.id}/admin-groups")
        if e:
            handle_api_error(bot, call.message.chat.id,
                             call.message.message_id)
            return
        groups = result["data"]
        if not groups:
            bot.edit_message_text(
                add_comm_main_menu("У вас нет групп, которыми вы управляете."),
                call.message.chat.id,
                call.message.message_id,
            )
            return

        bot.edit_message_text(
            "Вы управляете этими группами:",
            call.message.chat.id,
            call.message.message_id,
        )
        for group in groups:
            text = f"📍 <b>{group['title']}</b>\n🔑 Токен для вступления: <code>{group['join_token']}</code>"
            bot.send_message(
                call.message.chat.id,
                text,
                reply_markup=delete_group_button(group["id"]),
            )
        bot.send_message(call.message.chat.id, MAIN_MENU)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("delete_group_"))
    def delete_group(call: CallbackQuery):
        group_id = call.data.split("_")[-1]

        # Check if user is admin
        if not is_admin_user(call.from_user.username):
            bot.edit_message_text(
                add_comm_main_menu(
                    "У вас нет прав для удаления групп. Обратитесь к администратору."),
                call.message.chat.id,
                call.message.message_id,
            )
            return

        result, e = api_delete(
            f"group/{group_id}/delete", {"telegram_id": call.from_user.id}
        )

        if e:
            handle_api_error(bot, call.message.chat.id,
                             call.message.message_id)
            return

        if result:
            bot.edit_message_text(
                add_comm_main_menu("Группа удалена."),
                call.message.chat.id,
                call.message.message_id,
            )
        else:
            bot.edit_message_text(
                add_comm_main_menu("Ошибка при удалении группы."),
                call.message.chat.id,
                call.message.message_id,
            )

    @bot.callback_query_handler(func=lambda call: call.data == "add_manage_group")
    def add_group_title(call: CallbackQuery):
        """Prompt admin user to enter group title"""
        bot.answer_callback_query(call.id)

        # Check if user is admin
        if not is_admin_user(call.from_user.username):
            bot.edit_message_text(
                add_comm_main_menu(
                    "У вас нет прав для создания групп. Обратитесь к администратору."),
                call.message.chat.id,
                call.message.message_id,
            )
            return

        bot.edit_message_text(
            "Введите название новой группы:",
            call.message.chat.id,
            call.message.message_id,
        )
        bot.set_state(call.from_user.id, AddGroupState.title,
                      call.message.chat.id)

    @bot.message_handler(state=AddGroupState.title)
    def receive_group_title(message: Message):
        """Handle group title input and create group"""
        # Check if user is admin
        if not is_admin_user(message.from_user.username):
            bot.send_message(
                message.chat.id,
                add_comm_main_menu(
                    "У вас нет прав для создания групп. Обратитесь к администратору.")
            )
            bot.delete_state(message.from_user.id, message.chat.id)
            return

        title = message.text

        payload = {"title": title, "telegram_id": message.from_user.id}

        result, e = api_post("group/create", payload)

        if e:
            handle_api_error(bot, message.chat.id)
            bot.delete_state(message.from_user.id, message.chat.id)
            return

        data = result["data"]
        if "group_link" in data and "join_token" in data:
            bot.send_message(
                message.chat.id,
                f"Группа создана ✅\n"
                f"📝 Название: <b>{title}</b>\n"
                f"🔑 Токен для вступления: <code>{data['join_token']}</code>"
            )
            bot.send_message(message.chat.id, MAIN_MENU)
        else:
            bot.send_message(
                message.chat.id,
                add_comm_main_menu("Ошибка при создании группы.")
            )

        bot.delete_state(message.from_user.id, message.chat.id)
