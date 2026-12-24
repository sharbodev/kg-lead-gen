import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

os.environ["TWOGIS_API_KEY"] = "test"
os.environ["GEMINI_API_KEY"] = ""
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scraper as scraper_module
from personalizer import Personalizer
from scraper import TwoGisScraper


@pytest.fixture
def scraper(monkeypatch):
    monkeypatch.setattr(scraper_module, "Database", MagicMock())
    monkeypatch.setattr(scraper_module.time, "sleep", lambda s: None)
    return TwoGisScraper()


def item(*phones):
    return {"id": 1, "contact_groups": [{"contacts": [{"type": "phone", "value": p} for p in phones]}]}


@pytest.mark.parametrize("phones,expected", [
    (["+996312123456", "+996555123456"], "+996555123456"),
    (["0312123456", "0700123456"], "+996700123456"),
    (["+996312123456"], "+996312123456"),
])
def test_mobile_number_is_preferred(scraper, phones, expected):
    assert scraper.process_item(item(*phones), "Бишкек", "кафе")["international_phone"] == expected


@pytest.mark.parametrize("phone,digits", [
    ("+996555123456", "996555123456"), ("0555123456", "996555123456"),
    ("555123456", "996555123456"), ("+77011234567", "77011234567"),
])
def test_whatsapp_link(phone, digits):
    assert Personalizer.create_wa_link(None, phone, "Привет").startswith(f"https://wa.me/{digits}?")


def test_rate_limit_is_retried(scraper):
    limited = MagicMock(status_code=429)
    limited.raise_for_status.side_effect = requests.HTTPError(response=limited)
    ok = MagicMock()
    ok.json.return_value = {"meta": {"code": 200}, "result": {}}
    scraper.session = MagicMock()
    scraper.session.get.side_effect = [limited, ok]
    assert scraper.search_businesses("кафе") == ok.json.return_value
