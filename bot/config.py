# -*- coding: utf-8 -*-

import os
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(env_path)

API_URL = os.getenv("API_URL")
MAP_URL = os.getenv("MAP_URL")
BOT_TOKEN = os.getenv("BOT_TOKEN")
BOT_NAME = os.getenv("BOT_NAME")
HELP_USERNAMES = os.getenv("HELP_USERNAMES")
TIMEOUT = int(os.getenv("TIMEOUT", 10))
SHARED_STORAGE_PATH = os.getenv("SHARED_STORAGE_PATH", "./storage")
FINAL_STAGE_TRAINING = 4
LOCAL_LAUNCH = int(os.getenv("LOCAL_LAUNCH", 0))
