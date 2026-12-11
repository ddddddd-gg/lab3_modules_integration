import os
import sys
import django
import pytest

# добавляем корень проекта и папку src в пути поиска Python
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")

sys.path.insert(0, ROOT_DIR)
sys.path.insert(0, SRC_DIR)

# сначала инициализируем настройки Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "matrix_site.settings")
django.setup()

# только после django.setup() импортируем APIClient
from rest_framework.test import APIClient


# общая фикстура REST API клиента для всех тестов
@pytest.fixture
def api_client():
    return APIClient()
