from datetime import UTC, date, datetime
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def snapshot_date() -> date:
    return date(2024, 1, 1)


@pytest.fixture
def scraped_at() -> datetime:
    return datetime(2024, 1, 1, 12, 0, tzinfo=UTC)
