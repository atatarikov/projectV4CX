# -*- coding: utf-8 -*-

from telebot.types import Message
from telebot import TeleBot
import logging
from utils.texts import ABOUT_MESSAGE, HELP_MESSAGE, main_message
from utils.api import (
    api_get,
    api_post,
    handle_api_error,
    get_training_stage,
)
from keyboards.inline import (
    main_menu_keyboard,
    add_comm_main_menu,
    admin_menu_keyboard,
)

logger = logging.getLogger(__name__)


def register_handlers(bot: TeleBot):

    @bot.message_handler(commands=["start", "main"])
    def handle_start(message: Message):
        user_tg = message.from_user
        # storage = UserStorage(bot, user_tg.id, message.chat.id)
        # Если training_stage есть, то мы уже получали пользователя, т.е. он есть уже в базе
        # training_stage = storage.get_data("training_stage")

        training_stage = get_training_stage(bot, user_tg, message.chat.id)
        args = message.text.split()

        # Handle invite codes (both direct codes like Y2UMGH and deep links like join_abc123)
        if len(args) > 1:
            invite_param = args[1]

            # Check if it's a deep link format: /start join_abc123
            if invite_param.startswith("join_"):
                invite_code = invite_param.split("join_", 1)[1]
                logger.info(
                    f"@{user_tg.username} использует ссылку приглашения: {invite_code}"
                )
            else:
                # Direct invite code (like Y2UMGH)
                invite_code = invite_param
                logger.info(
                    f"@{user_tg.username} использует прямой код приглашения: {invite_code}"
                )

            # Try to join using the invite code
            success = try_join_by_invite_code(
                bot, message, user_tg, invite_code)
            if success:
                return

        # Основное сообщение
        first_name = user_tg.first_name or "Дорогой друг"
        bot.send_message(
            message.chat.id,
            text=main_message(training_stage).format(first_name=first_name),
            reply_markup=main_menu_keyboard(bot, user_tg, message.chat.id),
        )

    def try_join_by_invite_code(bot: TeleBot, message: Message, user_tg, invite_code: str) -> bool:
        """Try to join a group using any type of invite code"""
        # First validate the invite code using the unified endpoint
        response, e = api_get(f"invite/{invite_code}/check")
        if e:
            handle_api_error(bot, message.chat.id)
            return False

        data = response["data"]
        if not data.get("valid"):
            text, markup = add_comm_main_menu(
                "Этот код приглашения недействителен или устарел.", with_button=True)
            bot.reply_to(
                message,
                text,
                reply_markup=markup
            )
            return False

        # Try to join by join_token first (more common case)
        response, e = api_post(
            "group/join-by-token",
            {"telegram_id": user_tg.id, "join_token": invite_code}
        )
        if not e:
            join_msg = response.get(
                "message", "Не удалось присоединиться к группе.")
            text, markup = add_comm_main_menu(join_msg, with_button=True)
            bot.reply_to(message, text, reply_markup=markup)
            return True

        # If join-by-token fails, try the group_link method as fallback
        response, e = api_post(
            f"group/{invite_code}/join", {"telegram_id": user_tg.id}
        )
        if e:
            handle_api_error(bot, message.chat.id)
            return False

        join_msg = response.get(
            "message", "Не удалось присоединиться к группе.")
        text, markup = add_comm_main_menu(join_msg, with_button=True)
        bot.reply_to(message, text, reply_markup=markup)
        return True

    @bot.message_handler(commands=["about"])
    def handle_about(message: Message):

        bot.send_message(
            message.chat.id,
            text=ABOUT_MESSAGE,
            reply_markup=main_menu_keyboard(
                bot, message.from_user, message.chat.id),
        )

    @bot.message_handler(commands=["help"])
    def handle_help(message: Message):
        text = HELP_MESSAGE

        bot.send_message(
            message.chat.id,
            text=text,
            reply_markup=main_menu_keyboard(
                bot, message.from_user, message.chat.id),
        )

    @bot.message_handler(commands=["cancel"])
    def cancel_fsm(message: Message):
        state = bot.get_state(message.from_user.id, message.chat.id)
        if state is None:
            text, markup = add_comm_main_menu(
                "Нет активного действия.", with_button=True)
            bot.send_message(
                message.chat.id, text, reply_markup=markup
            )
            return

        bot.delete_state(message.from_user.id, message.chat.id)
        text, markup = add_comm_main_menu(
            "❌ Действие отменено.", with_button=True)
        bot.send_message(message.chat.id, text, reply_markup=markup)

    @bot.message_handler(commands=["admin03"])
    def admin03(message: Message):
        # Check if user is admin
        if not message.from_user.username or message.from_user.username not in ["kvendingoldo", "tatarikov"]:
            bot.send_message(
                message.chat.id,
                text="У вас нет доступа к административному меню.",
            )
            return

        bot.send_message(
            message.chat.id,
            text="Вы попали в скрытое меню",
            reply_markup=admin_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda call: call.data == "main_menu")
    def handle_main_menu_callback(call):
        # Основное сообщение
        bot.answer_callback_query(callback_query_id=call.id)
        first_name = call.from_user.first_name or "Дорогой друг"
        training_stage = get_training_stage(
            bot, call.from_user, call.message.chat.id)
        bot.send_message(
            call.message.chat.id,
            text=main_message(training_stage).format(first_name=first_name),
            reply_markup=main_menu_keyboard(
                bot, call.from_user, call.message.chat.id),
        )
