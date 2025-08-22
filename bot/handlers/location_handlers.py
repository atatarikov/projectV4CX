# -*- coding: utf-8 -*-

from telebot import TeleBot
from telebot.types import CallbackQuery, Message
import logging
from config import FINAL_STAGE_TRAINING
from utils.api import (
    api_get,
    api_post,
    api_delete,
    handle_api_error,
    get_training_stage,
    update_training_stage,
    get_all_tags,
)
from utils.states import AddLocationState
from keyboards.inline import (
    location_action_keyboard,
    add_another_location,
    main_menu_keyboard,
    tag_selection_keyboard,
)
from utils.texts import main_message


logger = logging.getLogger(__name__)

ALL_CONTENT_TYPES = [
    "text",
    "audio",
    "document",
    "photo",
    "sticker",
    "video",
    "voice",
    "video_note",
    "contact",
    "location",
    "venue",
    "animation",
]


def register_handlers(bot: TeleBot):

    @bot.callback_query_handler(func=lambda call: call.data == "locations")
    def locations_menu(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        logger.info(f"User {call.from_user.id} opening locations menu")
        logger.info(
            f"User data: id={call.from_user.id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        bot.send_message(
            call.message.chat.id,
            "Что ты хочешь сделать с локациями?",
            reply_markup=location_action_keyboard(),
        )

        @bot.callback_query_handler(func=lambda call: call.data == "list_locations")
    def list_user_locations(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        logger.info(f"User {call.from_user.id} requesting locations")
        logger.info(
            f"User data: id={call.from_user.id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        result, e = api_get(f"user/{call.from_user.id}/locations")

        if e:
            handle_api_error(bot, call.message.chat.id,
                             call.message.message_id)
            return
        locations = result["data"]
        if not locations:
            bot.send_message(
                call.message.chat.id,
                "У тебя нет сохранённых локаций.",
                reply_markup=add_another_location(call.from_user),
            )
            return

        bot.send_message(
            call.message.chat.id,
            "Твои локации:",
        )
        for loc in locations:
            text = f"📍 <b>{loc['description']}</b>\nКоординаты: ({loc['latitude']}, {loc['longitude']})"
            keyboard = location_action_keyboard(loc["id"])
            bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        bot.send_message(
            call.message.chat.id, "Что ты хочешь сделать дальше?", reply_markup=add_another_location(call.from_user)
        )

        @bot.callback_query_handler(
            func=lambda call: call.data.startswith("delete_location_")
        )
    def delete_location(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        location_id = call.data.split("_")[-1]
        logger.info(
            f"User {call.from_user.id} deleting location {location_id}")
        logger.info(
            f"User data: id={call.from_user.id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        payload = {"telegram_id": call.from_user.id}
        logger.info(f"Delete location payload: {payload}")

        result, e = api_delete(f"location/{location_id}/delete", payload)

        if e:
            handle_api_error(bot, call.message.chat.id,
                             call.message.message_id)
            return

        if result:
            bot.send_message(
                call.message.chat.id,
                result["message"],
                reply_markup=add_another_location(call.from_user),
            )
        else:
            bot.send_message(
                call.message.chat.id,
                "Ошибка при удалении локации.",
                location_action_keyboard(),
            )

    @bot.callback_query_handler(func=lambda call: call.data == "add_location")
    def start_add_location(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        logger.info(f"User {call.from_user.id} starting to add location")
        logger.info(
            f"User data: id={call.from_user.id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        bot.send_message(
            call.message.chat.id,
            ("Введи описание для новой локации\n" "или отмени добавление /cancel"),
        )
        bot.set_state(
            call.from_user.id, AddLocationState.description, call.message.chat.id
        )

    @bot.message_handler(state=AddLocationState.description)
    def receive_description(message: Message):
        logger.info(
            f"User {message.from_user.id} provided description: {message.text}")
        logger.info(
            f"User data: id={message.from_user.id}, username={message.from_user.username}, first_name={message.from_user.first_name}")

        # пример как кнопку геолокации передать
        # markup = ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        # location_button = KeyboardButton(
        #     "📍Поделиться локацией",
        #     request_location=True
        # )
        # markup.add(location_button)
        # bot.send_message(message.chat.id, "Теперь отправьте геопозицию 📍", reply_markup=markup)

        bot.send_message(
            message.chat.id,
            (
                "📍 Отправь геопозицию через 📎 ('Прикрепить' -> 'Геопозиция' или 'Место')\n"
                "⚠️Можно приблизительную, — безопасность важнее всего!\n"
                "или отмени добавление /cancel"
            ),
        )
        bot.set_state(message.from_user.id,
                      AddLocationState.location, message.chat.id)
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            data["description"] = message.text
            logger.info(f"Stored description in user data: {data}")

    @bot.message_handler(
        state=AddLocationState.location, content_types=ALL_CONTENT_TYPES
    )
    def handle_location_state(message: Message):
        logger.info(
            f"User {message.from_user.id} sent location data: content_type={message.content_type}")
        logger.info(
            f"User data: id={message.from_user.id}, username={message.from_user.username}, first_name={message.from_user.first_name}")

        if message.content_type == "location":
            latitude = message.location.latitude
            longitude = message.location.longitude
            venue_parts = []
            logger.info(
                f"Location coordinates: lat={latitude}, lng={longitude}")
        elif message.content_type == "venue":
            latitude = message.venue.location.latitude
            longitude = message.venue.location.longitude
            venue_parts = []
            if message.venue.title:
                venue_parts.append(message.venue.title)
            if message.venue.address:
                venue_parts.append(message.venue.address)
            logger.info(
                f"Venue coordinates: lat={latitude}, lng={longitude}, venue_parts={venue_parts}")
        else:
            warning_msg = (
                "❌ Ты находишься в режиме добавления локации.\n"
                "Пожалуйста, отправь геопозицию через 📎 (кнопка 'Прикрепить' -> 'Геопозиция' или 'Место')\n"
                "Или отправь /cancel для отмены"
            )
            bot.send_message(message.chat.id, warning_msg)

            logger.warning(
                f"User {message.from_user.id} sent wrong content type in location state: "
                f"{message.content_type}"
            )
            return  # Выходим из функции, чтобы не выполнять остальной код

        # Обработка location или venue
        with bot.retrieve_data(message.from_user.id, message.chat.id) as data:
            base_description = data.get("description", "")

            if venue_parts:
                venue_info = ", ".join(venue_parts)
                description = (
                    f"{base_description} ({venue_info})"
                    if base_description
                    else f"({venue_info})"
                )
            else:
                description = base_description

            # Сохраняем данные о локации и переходим к выбору тегов
            data["latitude"] = latitude
            data["longitude"] = longitude
            data["description"] = description

            # Получаем доступные теги
            logger.info(f"Getting tags for user {message.from_user.id}")
            tags_result, tags_error = get_all_tags()
            logger.info(f"Tags result: {tags_result}, error: {tags_error}")

            if tags_error:
                # Если не удалось получить теги, создаем локацию без них
                logger.error(
                    f"Failed to get tags for user {message.from_user.id}: {tags_error}")
                bot.send_message(
                    message.chat.id,
                    "⚠️ Не удалось загрузить теги. Создаю локацию без тегов..."
                )
                create_location_without_tags(bot, message, data)
                return

            # Показываем выбор тегов
            bot.send_message(
                message.chat.id,
                "🏷️ Выбери теги для локации (можно выбрать несколько):",
                reply_markup=tag_selection_keyboard(
                    [], tags_result.get("data", []))
            )
            bot.set_state(message.from_user.id,
                          AddLocationState.tags, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("toggle_tag_"))
    def toggle_tag_selection(call: CallbackQuery):
        """Переключение выбора тега"""
        bot.answer_callback_query(call.id)

        tag_id = int(call.data.split("_")[-1])
        logger.info(f"User {call.from_user.id} toggling tag {tag_id}")

        with bot.retrieve_data(call.from_user.id, call.message.chat.id) as data:
            selected_tags = data.get("selected_tags", [])
            logger.info(f"Current selected tags: {selected_tags}")

            if tag_id in selected_tags:
                selected_tags.remove(tag_id)
                logger.info(f"Removed tag {tag_id}")
            else:
                selected_tags.append(tag_id)
                logger.info(f"Added tag {tag_id}")

            data["selected_tags"] = selected_tags

            # Обновляем клавиатуру
            tags_result, _ = get_all_tags()
            all_tags = tags_result.get("data", []) if tags_result else []

            bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=tag_selection_keyboard(selected_tags, all_tags)
            )

    @bot.callback_query_handler(func=lambda call: call.data == "tags_done")
    def finish_tag_selection(call: CallbackQuery):
        """Завершение выбора тегов и создание локации"""
        bot.answer_callback_query(call.id)

        logger.info(f"User {call.from_user.id} finishing tag selection")

        with bot.retrieve_data(call.from_user.id, call.message.chat.id) as data:
            selected_tags = data.get("selected_tags", [])
            logger.info(f"Final selected tags: {selected_tags}")
            logger.info(f"Location data: {data}")

            # Создаем локацию с тегами
            create_location_with_tags(bot, call.message, data, selected_tags)

    @bot.callback_query_handler(func=lambda call: call.data == "tags_skip")
    def skip_tag_selection(call: CallbackQuery):
        """Пропуск выбора тегов"""
        bot.answer_callback_query(call.id)

        logger.info(f"User {call.from_user.id} skipping tag selection")

        with bot.retrieve_data(call.from_user.id, call.message.chat.id) as data:
            logger.info(f"Location data without tags: {data}")
            # Создаем локацию без тегов
            create_location_without_tags(bot, call.message, data)

    def create_location_with_tags(bot, message, data, selected_tags):
        """Создание локации с выбранными тегами"""
        payload = {
            "telegram_id": message.from_user.id,
            "username": message.from_user.username,
            "first_name": message.from_user.first_name,
            "description": data["description"],
            "latitude": data["latitude"],
            "longitude": data["longitude"],
            "tag_ids": [int(tag_id) for tag_id in selected_tags] if selected_tags else []
        }

        logger.info(f"Creating location with tags: {payload}")
        result, e = api_post("location/add", payload)

        if e:
            logger.error(f"Error creating location with tags: {e}")
            handle_api_error(bot, message.chat.id)
            return

        # Показываем успешное сообщение
        show_success_message(bot, message, data)

    def create_location_without_tags(bot, message, data):
        """Создание локации без тегов"""
        payload = {
            "telegram_id": message.from_user.id,
            "username": message.from_user.username,
            "first_name": message.from_user.first_name,
            "description": data["description"],
            "latitude": data["latitude"],
            "longitude": data["longitude"],
            "tag_ids": []
        }

        logger.info(f"Creating location without tags: {payload}")
        result, e = api_post("location/add", payload)

        if e:
            logger.error(f"Error creating location without tags: {e}")
            handle_api_error(bot, message.chat.id)
            return

        # Показываем успешное сообщение
        show_success_message(bot, message, data)

    def show_success_message(bot, message, data):
        """Показать сообщение об успешном создании локации"""
        logger.info(f"Showing success message for user {message.from_user.id}")

        training_stage = get_training_stage(
            bot, message.from_user, message.chat.id)

        if training_stage < FINAL_STAGE_TRAINING:
            if training_stage < 3:
                training_stage = 3
                training_stage, error = update_training_stage(
                    bot, message.from_user.id, training_stage, message.chat.id
                )
                if error:
                    return
            bot.send_message(
                message.chat.id,
                text=main_message(training_stage).format(
                    first_name=message.from_user.first_name
                ),
                reply_markup=main_menu_keyboard(
                    bot, message.from_user, message.chat.id
                ),
            )
            bot.delete_state(message.from_user.id, message.chat.id)
            return

        bot.send_message(
            message.chat.id,
            ("✅Локация успешно добавлена\nМожешь добавить еще точки 🤗"),
            reply_markup=add_another_location(message.from_user),
        )

        bot.delete_state(message.from_user.id, message.chat.id)
