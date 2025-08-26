# -*- coding: utf-8 -*-

from telebot import TeleBot
from telebot.types import CallbackQuery, Message
import logging
from config import FINAL_STAGE_TRAINING
from utils.api import (
    api_get,
    api_post,
    api_delete,
    api_put,
    handle_api_error,
    get_training_stage,
    update_training_stage,
    get_all_tags,
    get_location_by_id,
    update_location,
)
from utils.states import AddLocationState, EditLocationState
from keyboards.inline import (
    location_action_keyboard,
    add_another_location,
    main_menu_keyboard,
    tag_selection_keyboard,
    edit_location_keyboard,
    edit_cancel_keyboard,
)
from utils.texts import main_message, EDIT_LOCATION_MESSAGES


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


# Временное хранилище для location_id при редактировании
edit_location_cache = {}

# Временное хранилище для выбранных тегов при редактировании
edit_tags_cache = {}


def register_handlers(bot: TeleBot):

    @bot.callback_query_handler(func=lambda call: call.data == "locations")
    def locations_menu(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        user_id = int(call.from_user.id)
        logger.info(f"User {user_id} opening locations menu")
        logger.info(
            f"User data: id={user_id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        bot.send_message(
            call.message.chat.id,
            "Что ты хочешь сделать с локациями?",
            reply_markup=location_action_keyboard(),
        )

    @bot.callback_query_handler(func=lambda call: call.data == "list_locations")
    def list_user_locations(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        user_id = int(call.from_user.id)
        logger.info(f"User {user_id} requesting locations")
        logger.info(
            f"User data: id={user_id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        result, e = api_get(f"user/{user_id}/locations")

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
            # Формируем текст с тегами
            text = f"📍 <b>{loc['description']}</b>\nКоординаты: ({loc['latitude']}, {loc['longitude']})"

            # Добавляем теги, если они есть
            if loc.get('tags') and len(loc['tags']) > 0:
                tags_text = "🏷️ Теги: " + \
                    ", ".join([tag['name'] for tag in loc['tags']])
                text += f"\n{tags_text}"
            else:
                text += "\n🏷️ Теги: не указаны"

            keyboard = location_action_keyboard(loc["id"])
            bot.send_message(call.message.chat.id, text, reply_markup=keyboard)
        bot.send_message(
            call.message.chat.id, "Что ты хочешь сделать дальше?", reply_markup=add_another_location(call.from_user)
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("delete_location_"))
    def delete_location(call: CallbackQuery):
        bot.answer_callback_query(call.id)

        location_id = call.data.split("_")[-1]
        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} deleting location {location_id}")
        logger.info(
            f"User data: id={user_id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        payload = {"telegram_id": user_id}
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

        user_id = int(call.from_user.id)
        logger.info(f"User {user_id} starting to add location")
        logger.info(
            f"User data: id={user_id}, username={call.from_user.username}, first_name={call.from_user.first_name}")

        bot.send_message(
            call.message.chat.id,
            ("Введи описание для новой локации\n" "или отмени добавление /cancel"),
        )
        bot.set_state(
            user_id, AddLocationState.description, call.message.chat.id
        )

    @bot.message_handler(state=AddLocationState.description)
    def receive_description(message: Message):
        user_id = int(message.from_user.id)
        logger.info(
            f"User {user_id} provided description: {message.text}")
        logger.info(
            f"User data: id={user_id}, username={message.from_user.username}, first_name={message.from_user.first_name}")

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
        bot.set_state(user_id,
                      AddLocationState.location, message.chat.id)
        with bot.retrieve_data(user_id, message.chat.id) as data:
            data["description"] = message.text
            logger.info(f"Stored description in user data: {data}")

    @bot.message_handler(
        state=AddLocationState.location, content_types=ALL_CONTENT_TYPES
    )
    def handle_location_state(message: Message):
        user_id = int(message.from_user.id)
        logger.info(
            f"User {user_id} sent location data: content_type={message.content_type}")
        logger.info(
            f"User data: id={user_id}, username={message.from_user.username}, first_name={message.from_user.first_name}")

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
                f"User {user_id} sent wrong content type in location state: "
                f"{message.content_type}"
            )
            return  # Выходим из функции, чтобы не выполнять остальной код

        # Обработка location или venue
        with bot.retrieve_data(user_id, message.chat.id) as data:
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
            data["selected_tags"] = []  # Инициализируем пустой список тегов

            # Получаем доступные теги
            logger.info(f"Getting tags for user {user_id}")
            tags_result, tags_error = get_all_tags()
            logger.info(f"Tags result: {tags_result}, error: {tags_error}")

            if tags_error:
                # Если не удалось получить теги, создаем локацию без них
                logger.error(
                    f"Failed to get tags for user {user_id}: {tags_error}")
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
                    [], tags_result.get("data", []), show_skip=True)
            )
            bot.set_state(user_id,
                          AddLocationState.tags, message.chat.id)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("toggle_tag_"))
    def toggle_tag_selection(call: CallbackQuery):
        """Переключение выбора тега"""
        bot.answer_callback_query(call.id)

        tag_id = int(call.data.split("_")[-1])
        user_id = int(call.from_user.id)
        logger.info(f"User {user_id} toggling tag {tag_id}")

        # Проверяем, редактируем ли мы теги или создаем новую локацию
        if user_id in edit_tags_cache:
            # Редактируем теги существующей локации
            selected_tags = edit_tags_cache[user_id].copy()
            logger.info(
                f"Editing tags for location, current selected tags: {selected_tags}")

            if tag_id in selected_tags:
                selected_tags.remove(tag_id)
                logger.info(f"Removed tag {tag_id}")
            else:
                selected_tags.append(tag_id)
                logger.info(f"Added tag {tag_id}")

            # Обновляем кэш
            edit_tags_cache[user_id] = selected_tags
            logger.info(
                f"Updated tags cache for user {user_id}: {selected_tags}")

        else:
            # Создаем новую локацию - используем старый подход с bot.retrieve_data
            try:
                with bot.retrieve_data(user_id, call.message.chat.id) as data:
                    selected_tags = data.get("selected_tags", [])
                    logger.info(
                        f"Creating new location, current selected tags: {selected_tags}")

                    if tag_id in selected_tags:
                        selected_tags.remove(tag_id)
                        logger.info(f"Removed tag {tag_id}")
                    else:
                        selected_tags.append(tag_id)
                        logger.info(f"Added tag {tag_id}")

                    data["selected_tags"] = selected_tags
            except Exception as e:
                logger.error(f"Error retrieving data for user {user_id}: {e}")
                bot.answer_callback_query(
                    call.id, "❌ Произошла ошибка. Попробуйте снова.")
                return

        # Обновляем клавиатуру
        tags_result, _ = get_all_tags()
        all_tags = tags_result.get("data", []) if tags_result else []

        bot.edit_message_reply_markup(
            call.message.chat.id,
            call.message.message_id,
            reply_markup=tag_selection_keyboard(
                selected_tags, all_tags, show_skip=True)
        )

    @bot.callback_query_handler(func=lambda call: call.data == "tags_done")
    def finish_tag_selection(call: CallbackQuery):
        """Завершение выбора тегов и создание локации"""
        bot.answer_callback_query(call.id)

        user_id = int(call.from_user.id)
        logger.info(f"User {user_id} finishing tag selection")

        # Проверяем, редактируем ли мы теги или создаем новую локацию
        if user_id in edit_location_cache and user_id in edit_tags_cache:
            # Редактируем теги существующей локации
            location_id = edit_location_cache[user_id]
            selected_tags = edit_tags_cache[user_id]

            logger.info(
                f"Editing tags for location {location_id}, final selected tags: {selected_tags}")

            # Обновляем теги
            update_data = {"tag_ids": [int(tag_id) for tag_id in selected_tags] if selected_tags else [
            ], "telegram_id": user_id}
            result, error = update_location(location_id, update_data)

            if error:
                logger.error(f"Error updating location tags: {error}")
                handle_api_error(bot, call.message.chat.id)
                return

            # Очищаем кэш после использования
            del edit_location_cache[user_id]
            del edit_tags_cache[user_id]
            logger.info(f"Cleared cache for user {user_id}")

            bot.send_message(
                call.message.chat.id,
                EDIT_LOCATION_MESSAGES['success'],
                reply_markup=add_another_location(call.from_user)
            )
        else:
            # Создаем новую локацию с тегами - используем старый подход
            try:
                with bot.retrieve_data(user_id, call.message.chat.id) as data:
                    selected_tags = data.get("selected_tags", [])
                    logger.info(
                        f"Creating new location, final selected tags: {selected_tags}")
                    logger.info(f"Location data: {data}")

                    # Создаем новую локацию с тегами
                    create_location_with_tags(bot, call, data, selected_tags)
            except Exception as e:
                logger.error(f"Error retrieving data for user {user_id}: {e}")
                bot.answer_callback_query(
                    call.id, "❌ Произошла ошибка. Попробуйте снова.")
                return

    @bot.callback_query_handler(func=lambda call: call.data == "tags_skip")
    def skip_tag_selection(call: CallbackQuery):
        """Пропуск выбора тегов"""
        bot.answer_callback_query(call.id)

        user_id = int(call.from_user.id)
        logger.info(f"User {user_id} skipping tag selection")

        # Проверяем, редактируем ли мы теги или создаем новую локацию
        if user_id in edit_location_cache and user_id in edit_tags_cache:
            # Редактируем теги существующей локации (убираем все теги)
            location_id = edit_location_cache[user_id]

            logger.info(
                f"Editing tags for location {location_id}, removing all tags")

            # Обновляем теги (убираем все)
            update_data = {"tag_ids": [], "telegram_id": user_id}
            result, error = update_location(location_id, update_data)

            if error:
                logger.error(f"Error updating location tags: {error}")
                handle_api_error(bot, call.message.chat.id)
                return

            # Очищаем кэш после использования
            del edit_location_cache[user_id]
            del edit_tags_cache[user_id]
            logger.info(f"Cleared cache for user {user_id}")

            bot.send_message(
                call.message.chat.id,
                EDIT_LOCATION_MESSAGES['success'],
                reply_markup=add_another_location(call.from_user)
            )
        else:
            # Создаем новую локацию без тегов - используем старый подход
            try:
                with bot.retrieve_data(user_id, call.message.chat.id) as data:
                    logger.info(
                        f"Creating new location without tags, location data: {data}")

                    # Создаем новую локацию без тегов
                    create_location_without_tags(bot, call, data)
            except Exception as e:
                logger.error(f"Error retrieving data for user {user_id}: {e}")
                bot.answer_callback_query(
                    call.id, "❌ Произошла ошибка. Попробуйте снова.")
                return

    def create_location_with_tags(bot, call, data, selected_tags):
        """Создание локации с выбранными тегами"""
        payload = {
            "telegram_id": call.from_user.id,
            "username": call.from_user.username,
            "first_name": call.from_user.first_name,
            "description": data["description"],
            "latitude": data["latitude"],
            "longitude": data["longitude"],
            "tag_ids": [int(tag_id) for tag_id in selected_tags] if selected_tags else []
        }

        logger.info(f"Creating location with tags: {payload}")
        result, e = api_post("location/add", payload)

        if e:
            logger.error(f"Error creating location with tags: {e}")
            handle_api_error(bot, call.message.chat.id)
            return

        # Показываем успешное сообщение
        show_success_message(bot, call, data)

    def create_location_without_tags(bot, call, data):
        """Создание локации без тегов"""
        payload = {
            "telegram_id": call.from_user.id,
            "username": call.from_user.username,
            "first_name": call.from_user.first_name,
            "description": data["description"],
            "latitude": data["latitude"],
            "longitude": data["longitude"],
            "tag_ids": []
        }

        logger.info(f"Creating location without tags: {payload}")
        result, e = api_post("location/add", payload)

        if e:
            logger.error(f"Error creating location without tags: {e}")
            handle_api_error(bot, call.message.chat.id)
            return

        # Показываем успешное сообщение
        show_success_message(bot, call, data)

    def show_success_message(bot, call, data):
        """Показать сообщение об успешном создании локации"""
        user_id = int(call.from_user.id)
        logger.info(f"Showing success message for user {user_id}")

        training_stage = get_training_stage(
            bot, call.from_user, call.message.chat.id)

        if training_stage < FINAL_STAGE_TRAINING:
            if training_stage < 3:
                training_stage = 3
                training_stage, error = update_training_stage(
                    bot, user_id, training_stage, call.message.chat.id
                )
                if error:
                    return
            bot.send_message(
                call.message.chat.id,
                text=main_message(training_stage).format(
                    first_name=call.from_user.first_name
                ),
                reply_markup=main_menu_keyboard(
                    bot, call.from_user, call.message.chat.id
                ),
            )
            bot.delete_state(user_id, call.message.chat.id)
            return

        bot.send_message(
            call.message.chat.id,
            ("✅Локация успешно добавлена\nМожешь добавить еще точки 🤗"),
            reply_markup=add_another_location(call.from_user),
        )

        bot.delete_state(user_id, call.message.chat.id)

    # === ОБРАБОТЧИКИ РЕДАКТИРОВАНИЯ ЛОКАЦИЙ ===

    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_location_"))
    def edit_location_menu(call: CallbackQuery):
        """Показать меню редактирования локации"""
        bot.answer_callback_query(call.id)

        location_id = call.data.split("_")[-1]
        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} opening edit menu for location {location_id}")

        bot.send_message(
            call.message.chat.id,
            EDIT_LOCATION_MESSAGES['start'],
            reply_markup=edit_location_keyboard(location_id)
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_description_"))
    def start_edit_description(call: CallbackQuery):
        """Начать редактирование описания локации"""
        bot.answer_callback_query(call.id)

        location_id = int(call.data.split("_")[-1])
        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} editing description for location {location_id}")

        logger.info(
            f"User {user_id} is editing description for location {location_id}")
        logger.info(f"Ready to receive new description from user {user_id}")

        # Сохраняем location_id в кэше для пользователя
        edit_location_cache[user_id] = location_id
        logger.info(f"Cached location_id {location_id} for user {user_id}")

        # Устанавливаем состояние для редактирования описания
        bot.set_state(user_id, EditLocationState.description,
                      call.message.chat.id)
        logger.info(f"Set EditLocationState.description for user {user_id}")

        # Проверяем, что состояние действительно установлено
        check_state = bot.get_state(user_id, call.message.chat.id)
        logger.info(f"State after setting for user {user_id}: {check_state}")
        logger.info(
            f"EditLocationState.description value: {EditLocationState.description}")

        # Отправляем сообщение с location_id в callback_data кнопки "Отмена"
        message_text = EDIT_LOCATION_MESSAGES['description']

        bot.send_message(
            call.message.chat.id,
            message_text,
            reply_markup=edit_cancel_keyboard(location_id)
        )
        logger.info(
            f"Sent edit description message to user {user_id} with location_id {location_id}")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_position_"))
    def start_edit_position(call: CallbackQuery):
        """Начать редактирование позиции локации"""
        bot.answer_callback_query(call.id)

        location_id = int(call.data.split("_")[-1])
        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} editing position for location {location_id}")

        logger.info(
            f"User {user_id} is editing position for location {location_id}")
        logger.info(f"Ready to receive new position from user {user_id}")
        bot.send_message(
            call.message.chat.id,
            EDIT_LOCATION_MESSAGES['location'],
            reply_markup=edit_cancel_keyboard()
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("edit_tags_"))
    def start_edit_tags(call: CallbackQuery):
        """Начать редактирование тегов локации"""
        bot.answer_callback_query(call.id)

        location_id = int(call.data.split("_")[-1])
        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} editing tags for location {location_id}")

        logger.info(
            f"User {user_id} is editing tags for location {location_id}")

        # Получаем доступные теги
        tags_result, tags_error = get_all_tags()
        if tags_error:
            handle_api_error(bot, call.message.chat.id)
            return

        # Получаем текущие теги локации
        location_result, location_error = get_location_by_id(location_id)
        if location_error:
            handle_api_error(bot, call.message.chat.id)
            return

        current_tags = location_result.get("data", {}).get("tags", [])
        current_tag_ids = [tag["id"] for tag in current_tags]

        logger.info(
            f"User {user_id} will edit tags for location {location_id}")
        logger.info(f"Current tags: {current_tag_ids}")

        # Сохраняем location_id и текущие теги в кэше для редактирования
        edit_location_cache[user_id] = location_id
        edit_tags_cache[user_id] = current_tag_ids.copy()
        logger.info(
            f"Cached location_id {location_id} and tags {current_tag_ids} for user {user_id}")

        bot.send_message(
            call.message.chat.id,
            EDIT_LOCATION_MESSAGES['tags'],
            reply_markup=tag_selection_keyboard(
                current_tag_ids, tags_result.get("data", []), show_skip=True)
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("back_to_location_"))
    def back_to_location(call: CallbackQuery):
        """Вернуться к просмотру локации"""
        bot.answer_callback_query(call.id)

        location_id = int(call.data.split("_")[-1])
        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} returning to location {location_id}")

        # Получаем информацию о локации
        location_result, location_error = get_location_by_id(location_id)
        if location_error:
            handle_api_error(bot, call.message.chat.id)
            return

        location = location_result.get("data", {})
        text = f"📍 <b>{location['description']}</b>\nКоординаты: ({location['latitude']}, {location['longitude']})"

        # Добавляем теги, если они есть
        if location.get('tags') and len(location['tags']) > 0:
            tags_text = "🏷️ Теги: " + \
                ", ".join([tag['name'] for tag in location['tags']])
            text += f"\n{tags_text}"
        else:
            text += "\n🏷️ Теги: не указаны"

        keyboard = location_action_keyboard(location_id)

        bot.send_message(call.message.chat.id, text, reply_markup=keyboard)

    @bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_edit"))
    def cancel_edit(call: CallbackQuery):
        """Отменить редактирование"""
        bot.answer_callback_query(call.id)

        user_id = int(call.from_user.id)

        # Извлекаем location_id из callback_data
        if call.data == "cancel_edit":
            location_id = None
        else:
            location_id = call.data.split("_")[-1]

        logger.info(
            f"User {user_id} cancelling edit for location {location_id}")

        # Очищаем состояние и кэш при отмене
        bot.delete_state(user_id, call.message.chat.id)
        if user_id in edit_location_cache:
            del edit_location_cache[user_id]
        logger.info(f"Cleared state and cache for user {user_id}")

        bot.send_message(
            call.message.chat.id,
            EDIT_LOCATION_MESSAGES['cancelled'],
            reply_markup=add_another_location(call.from_user)
        )

    # === ОБРАБОТЧИКИ СОСТОЯНИЙ РЕДАКТИРОВАНИЯ ===

    @bot.message_handler(state=EditLocationState.description)
    def receive_edit_description(message: Message):
        """Получить новое описание для редактирования"""
        user_id = int(message.from_user.id)
        logger.info(
            f"receive_edit_description called for user {user_id}")
        logger.info(
            f"User {user_id} provided new description: {message.text}")
        logger.info(f"Message content type: {message.content_type}")
        logger.info(f"Message chat ID: {message.chat.id}")

        # Проверяем текущее состояние пользователя
        current_state = bot.get_state(user_id, message.chat.id)
        logger.info(f"Current state for user {user_id}: {current_state}")

        # Получаем location_id из кэша
        chat_id = message.chat.id
        user_id = message.from_user.id

        # Проверяем, есть ли location_id в кэше для пользователя
        if user_id not in edit_location_cache:
            logger.warning(f"No location_id in cache for user {user_id}")
            bot.send_message(
                chat_id, "❌ Не удалось определить ID локации. Пожалуйста, попробуйте снова.")
            return

        location_id = edit_location_cache[user_id]
        logger.info(
            f"Retrieved location_id {location_id} from cache for user {user_id}")

        # Очищаем кэш после использования
        del edit_location_cache[user_id]
        logger.info(f"Cleared cache for user {user_id}")

        # Обновляем описание
        update_data = {"description": message.text, "telegram_id": user_id}
        logger.info(f"Update data prepared: {update_data}")
        result, error = update_location(location_id, update_data)
        logger.info(f"Update result: {result}")
        logger.info(f"Update error: {error}")

        if error:
            logger.error(f"Error updating location description: {error}")
            handle_api_error(bot, message.chat.id)
            return

        logger.info(f"Successfully updated location {location_id}")

        # Очищаем состояние после успешного обновления
        bot.delete_state(user_id, chat_id)
        logger.info(f"Cleared state for user {user_id}")

        logger.info(f"Sending success message to user {user_id}")

        # Отправляем детальное сообщение об успехе
        success_message = f"✅ Описание локации успешно обновлено!\n\nНовое описание: {message.text}\n\nТеперь вы можете продолжить редактирование или вернуться к списку локаций."

        bot.send_message(
            message.chat.id,
            success_message,
            reply_markup=add_another_location(message.from_user)
        )
        logger.info(f"Success message sent to user {user_id}")

    @bot.message_handler(state=EditLocationState.location, content_types=ALL_CONTENT_TYPES)
    def handle_edit_location_state(message: Message):
        """Обработать новую позицию для редактирования"""
        user_id = int(message.from_user.id)
        logger.info(
            f"User {user_id} sent new location data: content_type={message.content_type}")

        if message.content_type == "location":
            latitude = message.location.latitude
            longitude = message.location.longitude
        elif message.content_type == "venue":
            latitude = message.venue.location.latitude
            longitude = message.venue.location.longitude
        else:
            warning_msg = (
                "❌ Ты находишься в режиме редактирования позиции.\n"
                "Пожалуйста, отправь геопозицию через 📎 (кнопка 'Прикрепить' → 'Геопозиция' или 'Место')\n"
                "Или отправь /cancel для отмены"
            )
            bot.send_message(message.chat.id, warning_msg)
            return

        # Извлекаем location_id из текста предыдущего сообщения
        # Ищем сообщение с ID локации в чате
        chat_id = message.chat.id
        user_id = message.from_user.id

        # Получаем последние сообщения в чате
        try:
            # Ищем сообщение с ID локации
            location_id = None
            messages = bot.get_updates()

            # Ищем в последних сообщениях бота в этом чате
            for update in reversed(messages):
                if hasattr(update, 'message') and update.message and update.message.chat.id == chat_id:
                    if update.message.text and "📍 ID локации:" in update.message.text:
                        # Извлекаем ID из текста
                        import re
                        match = re.search(
                            r'📍 ID локации: (\d+)', update.message.text)
                        if match:
                            location_id = int(match.group(1))
                            break

            if not location_id:
                # Если не нашли, используем альтернативный способ
                logger.warning(
                    f"Could not find location_id in chat {chat_id}, using fallback")
                # Можно добавить кнопку "Отмена" или попросить пользователя выбрать локацию заново
                bot.send_message(
                    chat_id, "❌ Не удалось определить ID локации. Пожалуйста, попробуйте снова.")
                return

        except Exception as e:
            logger.error(f"Error extracting location_id: {e}")
            bot.send_message(
                chat_id, "❌ Произошла ошибка. Пожалуйста, попробуйте снова.")
            return

        logger.info(f"Extracted location_id: {location_id}")

        # Обновляем позицию
        update_data = {"latitude": latitude,
                       "longitude": longitude, "telegram_id": user_id}
        result, error = update_location(location_id, update_data)

        if error:
            logger.error(f"Error updating location position: {error}")
            handle_api_error(bot, message.chat.id)
            return

        logger.info(
            f"Successfully updated position for location {location_id}")

        # Отправляем детальное сообщение об успехе
        success_message = f"✅ Позиция локации успешно обновлена!\n\nНовые координаты:\n📍 Широта: {latitude}\n📍 Долгота: {longitude}\n\nТеперь вы можете продолжить редактирование или вернуться к списку локаций."

        bot.send_message(
            message.chat.id,
            success_message,
            reply_markup=add_another_location(message.from_user)
        )

    @bot.callback_query_handler(func=lambda call: call.data == "tags_done")
    def finish_edit_tag_selection(call: CallbackQuery):
        """Завершить выбор тегов для редактирования"""
        bot.answer_callback_query(call.id)

        user_id = int(call.from_user.id)
        logger.info(
            f"User {user_id} finishing tag selection for edit")

        # Получаем location_id и выбранные теги из кэша
        chat_id = call.message.chat.id
        user_id = call.from_user.id

        # Проверяем, есть ли данные в кэше
        if user_id not in edit_location_cache or user_id not in edit_tags_cache:
            logger.warning(f"No data in cache for user {user_id}")
            bot.send_message(
                chat_id, "❌ Не удалось определить данные для редактирования. Пожалуйста, попробуйте снова.")
            return

        location_id = edit_location_cache[user_id]
        selected_tags = edit_tags_cache[user_id]

        logger.info(
            f"Retrieved location_id {location_id} and tags {selected_tags} from cache for user {user_id}")

        # Очищаем кэш после использования
        del edit_location_cache[user_id]
        del edit_tags_cache[user_id]
        logger.info(f"Cleared cache for user {user_id}")

        # Обновляем теги
        update_data = {"tag_ids": [
            int(tag_id) for tag_id in selected_tags] if selected_tags else [], "telegram_id": user_id}
        result, error = update_location(location_id, update_data)

        if error:
            logger.error(f"Error updating location tags: {error}")
            handle_api_error(bot, call.message.chat.id)
            return

        logger.info(f"Successfully updated tags for location {location_id}")

        # Отправляем детальное сообщение об успехе
        if selected_tags:
            success_message = f"✅ Теги локации успешно обновлены!\n\nКоличество выбранных тегов: {len(selected_tags)}\n\nТеперь вы можете продолжить редактирование или вернуться к списку локаций."
        else:
            success_message = "✅ Теги локации успешно обновлены!\n\nВсе теги удалены с локации.\n\nТеперь вы можете продолжить редактирование или вернуться к списку локаций."

        bot.send_message(
            call.message.chat.id,
            success_message,
            reply_markup=add_another_location(call.from_user)
        )

    # === ОТЛАДОЧНЫЙ ОБРАБОТЧИК ===
    @bot.message_handler(func=lambda message: True)
    def debug_all_messages(message: Message):
        """Отладочный обработчик для всех сообщений"""
        user_id = message.from_user.id
        current_state = bot.get_state(user_id, message.chat.id)
        logger.info(
            f"DEBUG: Message from user {user_id}, state: {current_state}, text: {message.text}")
        # Не обрабатываем сообщение, просто логируем
