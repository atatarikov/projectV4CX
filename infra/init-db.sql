-- Инициализация базы данных с правильной кодировкой UTF-8
SET NAMES utf8mb4;

SET CHARACTER SET utf8mb4;

SET character_set_connection = utf8mb4;

-- Создаем базу данных с правильной кодировкой
CREATE DATABASE IF NOT EXISTS people_circles CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE people_circles;

-- Устанавливаем кодировку для текущей сессии
SET NAMES utf8mb4;

SET CHARACTER SET utf8mb4;

SET character_set_connection = utf8mb4;

SET character_set_database = utf8mb4;

SET character_set_results = utf8mb4;

SET character_set_server = utf8mb4;

-- Создаем пользователя с правильными настройками кодировки
CREATE USER IF NOT EXISTS 'app_user' @'%' IDENTIFIED BY 'app_password';

GRANT ALL PRIVILEGES ON people_circles.* TO 'app_user' @'%';

FLUSH PRIVILEGES;

-- Устанавливаем глобальные настройки кодировки
SET GLOBAL character_set_client = utf8mb4;

SET GLOBAL character_set_connection = utf8mb4;

SET GLOBAL character_set_results = utf8mb4;

SET GLOBAL collation_connection = utf8mb4_unicode_ci;
