from pathlib import Path

import pytest

from src.compatibility.socket_map import infer_socket
from src.compatibility.validator import IssueCode, validate_build
from src.config import DATA_DIR
from src.data.loader import load_all_components
from src.data.parsers import parse_memory_modules, parse_price
from src.data.repository import ComponentRepository


@pytest.fixture
def repo() -> ComponentRepository:
    frames = load_all_components(DATA_DIR)
    return ComponentRepository(frames)


def test_parse_memory_modules():
    assert parse_memory_modules("2,16") == (2, 16, 32)


def test_parse_price():
    assert parse_price("1,299.99") == 1299.99


def test_infer_socket_zen4():
    cpu = {"name": "AMD Ryzen 5 7600X", "microarchitecture": "Zen 4"}
    assert infer_socket(cpu) == "AM5"


def test_repository_search_cpu(repo: ComponentRepository):
    results = repo.search("cpu", max_price=200, limit=5)
    assert len(results) > 0
    assert all(r["price"] <= 200 for r in results)


def test_validate_socket_mismatch():
    build = {
        "cpu": {"name": "AMD Ryzen 5 7600X", "microarchitecture": "Zen 4", "tdp": 105, "price": 170},
        "motherboard": {"socket": "LGA1700", "form_factor": "ATX", "memory_slots": 4, "max_memory": 128, "price": 120},
        "memory": {"modules": "2,16", "price": 80},
        "storage": {"capacity": 1000, "price": 60},
        "power_supply": {"wattage": 650, "price": 80},
        "case": {"type": "ATX Mid Tower", "price": 70},
    }
    issues = validate_build(build, budget_usd=2000)
    assert any(i["code"] == IssueCode.SOCKET_MISMATCH for i in issues)
