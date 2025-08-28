# -*- coding: utf-8 -*-

import requests
import logging
from config import API_URL, TIMEOUT
from telebot import TeleBot
from telebot.types import User
from keyboards.inline import add_comm_main_menu
from typing import Tuple, Optional, Dict, Any

from utils import avatar

logger = logging.getLogger(__name__)


class APIError(Exception):
    """Базовый класс для ошибок API"""

    def __init__(self, message: str, status_code: int = None, details: Any = None):
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)


def _process_response(
    response: requests.Response,
) -> Tuple[Optional[Dict], Optional[APIError]]:
    """Обрабатывает ответ API в стандартном формате"""
    logger.info(f"Processing response with status {response.status_code}")
    logger.info(f"Response headers: {dict(response.headers)}")
    logger.info(f"Response text: {response.text[:1000]}")

    try:
        data = response.json()
        logger.info(f"Response data: {data}")
    except ValueError as e:
        logger.error(f"Failed to parse JSON response: {e}")
        logger.error(f"Response text: {response.text[:500]}")
        logger.error(
            f"Returning error response: (None, APIError) for JSON parse failure")
        return None, APIError("Invalid JSON response", response.status_code)

    if response.status_code >= 400:
        # Обрабатываем error response
        error_msg = data.get("message", "Unknown error")
        details = data.get("details")
        logger.error(f"API error: {error_msg}, details: {details}")
        logger.error(f"Response status: {response.status_code}")
        logger.error(f"Response data: {data}")
        logger.error(f"Returning error response: (None, APIError)")
        return None, APIError(error_msg, response.status_code, details)

    # Обрабатываем success response
    logger.info("API request successful")
    logger.info(f"Response data: {data}")
    logger.info(f"Returning success response: (data, None)")
    return data, None


def handle_api_error(
    bot: TeleBot, chat_id: int, message_id: int = None, text: str = None
) -> None:
    """
    Универсальная обработка ошибок API.

    Args:
        bot: Экземпляр TeleBot
        chat_id: ID чата для отправки сообщения
        message_id: ID сообщения для редактирования (если есть)
        text: Дополнительный текст перед сообщением об ошибке
    """
    logger.error(
        f"API error occurred. Chat ID: {chat_id}, Message ID: {message_id}, Text: {text}")
    error_msg = "⚠️ Что-то пошло не так. Попробуйте позже."
    full_msg = f"{text}\n{error_msg}" if text else error_msg
    text, markup = add_comm_main_menu(full_msg, with_button=True)
    if message_id:
        try:
            bot.edit_message_text(
                chat_id=chat_id, message_id=message_id, text=text, reply_markup=markup)
        except Exception as e:
            logger.error(f"Не удалось исправить сообщение: {e}")
            bot.send_message(chat_id, text, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=markup)


def api_get(endpoint: str):
    url = f"{API_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    logger.info(f"Making GET request to: {url}")

    if not API_URL:
        error_msg = "API_URL is not configured"
        logger.error(error_msg)
        return None, APIError(error_msg)

    try:
        response = requests.get(url, timeout=TIMEOUT)
        logger.info(f"Response status: {response.status_code}")
        logger.info(f"Response content: {response.text[:500]}")
        return _process_response(response)
    except Exception as e:
        log_data = {"method": "GET", "url": url, "error": str(e)}
        logger.error(f"API request failed: {log_data}")
        return None, APIError(f"Connection error: {str(e)}")


def api_post(endpoint: str, payload: dict):
    url = f"{API_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    logger.info(f"Making POST request to: {url}")
    logger.info(f"Payload: {payload}")

    if not API_URL:
        error_msg = "API_URL is not configured"
        logger.error(error_msg)
        return None, APIError(error_msg)

    try:
        response = requests.post(url, json=payload, timeout=TIMEOUT)
        logger.info(f"Response status: {response.status_code}")
        logger.info(f"Response content: {response.text[:500]}")
        return _process_response(response)
    except Exception as e:
        log_data = {
            "method": "POST",
            "url": url,
            "error": str(e),
            "payload": payload if payload else None,
        }
        logger.error(f"API request failed: {log_data}")
        return None, APIError(f"Connection error: {str(e)}")


def api_delete(endpoint: str, payload: dict = None):
    url = f"{API_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    logger.info(f"Making DELETE request to: {url}")

    if not API_URL:
        error_msg = "API_URL is not configured"
        logger.error(error_msg)
        return None, APIError(error_msg)

    try:
        response = requests.delete(url, json=payload, timeout=TIMEOUT)
        logger.info(f"Response status: {response.status_code}")
        logger.info(f"Response content: {response.text[:500]}")
        return _process_response(response)
    except Exception as e:
        log_data = {
            "method": "DELETE",
            "url": url,
            "error": str(e),
            "payload": payload if payload else None,
        }
        logger.error(f"API request failed: {log_data}")
        return None, APIError(f"Connection error: {str(e)}")


def update_training_stage(bot, telegram_id, new_training_stage, chat_id):
    api_response_user, error = api_post(
        "user/update_training_stage",
        {"telegram_id": telegram_id, "new_training_stage": new_training_stage},
    )
    if error:
        handle_api_error(
            bot,
            chat_id,
            None,
            "Не удалось обновить этап обучения",
        )
        return

    return new_training_stage, None


def get_training_stage(bot: TeleBot, user_tg: User, chat_id):
    # with bot.retrieve_data(user_tg.id, chat_id) as data:
    #     training_stage = data.get("training_stage")

    # if training_stage is None:
    user_data, error = get_or_create_user(user_tg)
    if error:
        handle_api_error(
            bot,
            chat_id,
            None,
            "Не удалось зарегистрировать пользователя",
        )
        return

    # Download user avatar
    tg_uid = user_tg.id
    logging.debug(f"[{tg_uid}] Trying to get photos for user")
    try:
        photos = bot.get_user_profile_photos(tg_uid)
        if len(photos.photos) > 0:
            logging.debug(f"[{tg_uid}] Photos are available")
            pfp = photos.photos[0][0]
            url = bot.get_file_url(pfp.file_id)
            logging.debug(f"[{tg_uid}] photo url is {url}")
            file_path = avatar.download_avatar(tg_uid, url)
            logging.debug(f"[{tg_uid}] file path is {url}")
            logging.info(file_path)
    except Exception as ex:
        logger.error(ex)

    training_stage = user_data.training_stage
    # storage.set_data("training_stage", training_stage)
    # with bot.retrieve_data(user_tg.id, chat_id) as data:
    #     data["training_stage"] = training_stage

    return training_stage


class UserData:
    """Класс для хранения данных пользователя и этапа обучения"""

    def __init__(self, tg_user: User, training_stage: int):
        self.user = tg_user  # Объект пользователя из telebot
        self.training_stage = training_stage  # Текущий этап обучения


def get_or_create_user(tg_user: User) -> Tuple[Optional[int], Optional[str]]:
    """
    Получает или создает пользователя через API

    Возвращает:
        tuple: (UserData, None) при успехе или (None, error) при ошибке
    """
    logger.info(
        f"Getting or creating user: telegram_id={tg_user.id}, username={tg_user.username}, first_name={tg_user.first_name}")

    # 1. Запрашиваем данные через API
    api_response, error = api_post(
        "user/add",
        {
            "telegram_id": tg_user.id,
            "username": tg_user.username,
            "first_name": tg_user.first_name,
        },
    )

    # 2. Если ошибка - возвращаем (None, error)
    if api_response is None:
        return None, error

    # 3. Извлекаем этап обучения (по умолчанию 0)
    training_stage = api_response['data']['training_stage']

    # 4. Создаем и возвращаем объект UserData
    return UserData(tg_user=tg_user, training_stage=training_stage), None


# TODO
# Всегда проверяйте, что username не None (многие пользователи скрывают его)
# Лучше использовать telegram_id для важных операций - он всегда уникален и доступен
# Для ответа используйте call.message.chat.id, чтобы ответить в тот же ча
# Пример с обработкой отсутствующего username:

# python
# @bot.callback_query_handler(func=lambda call: True)
# def handle_callback(call):
#     user = call.from_user
#     username = user.username or f"id{user.id}"
#     name = user.first_name or "Аноним"

#     bot.answer_callback_query(call.id, f"Привет, {name} (@{username})!")


def get_all_tags():
    """Получить все доступные теги"""
    logger.info("Getting all tags from API")
    result = api_get("tags")
    logger.info(f"Tags API result: {result}")
    return result


def add_location_with_tags(location_data):
    """Добавить локацию с тегами"""
    return api_post("location/add", location_data)


def update_location_tags(location_id, tags_data):
    """Обновить теги для локации"""
    return api_post(f"location/{location_id}/tags", tags_data)


def api_put(endpoint: str, payload: dict):
    """PUT запрос для обновления данных"""
    url = f"{API_URL.rstrip('/')}/{endpoint.lstrip('/')}"
    logger.info(f"Making PUT request to: {url}")
    logger.info(f"Payload: {payload}")
    logger.info(f"Full URL: {url}")
    logger.info(f"Request payload: {payload}")

    if not API_URL:
        error_msg = "API_URL is not configured"
        logger.error(error_msg)
        logger.error(
            f"Returning error response: (None, APIError) for missing API_URL")
        return None, APIError(error_msg)

    try:
        logger.info(f"Sending PUT request to {url} with payload: {payload}")
        response = requests.put(url, json=payload, timeout=TIMEOUT)
        logger.info(f"Response status: {response.status_code}")
        logger.info(f"Response content: {response.text[:500]}")
        logger.info(f"Response headers: {dict(response.headers)}")

        result = _process_response(response)
        logger.info(f"Processed response: {result}")
        return result

    except Exception as e:
        log_data = {"method": "PUT", "url": url,
                    "payload": payload, "error": str(e)}
        logger.error(f"API request failed: {log_data}")
        return None, APIError(f"Connection error: {str(e)}")


def get_location_by_id(location_id: str):
    """Получить информацию о локации по ID"""
    return api_get(f"location/{location_id}")


def update_location(location_id: str, update_data: dict):
    """Обновить локацию"""
    logger.info(
        f"update_location called with location_id: {location_id}, update_data: {update_data}")
    result = api_put(f"location/{location_id}/update", update_data)
    logger.info(f"update_location result: {result}")
    return result
