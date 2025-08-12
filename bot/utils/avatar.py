# -*- coding: utf-8 -*-

import os
import requests

from config import SHARED_STORAGE_PATH


def download_avatar(user_id, url):
    file_path = os.path.join(SHARED_STORAGE_PATH, f'{user_id}.jpg')

    # Create a directory if it doesn't exist
    os.makedirs(SHARED_STORAGE_PATH, exist_ok=True)
    with requests.get(url, stream=True) as response:
        response.raise_for_status()  # Raise an error for bad responses
        # Open the local file for writing
        with open(file_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)  # Write data to the file
    return file_path