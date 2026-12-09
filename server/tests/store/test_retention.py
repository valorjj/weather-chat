import pytest

from app.config import Settings
from app.main import create_app, purge_expired_reports
from app.store import SqliteReportRepo

NOW = 1_800_000_000
DAY = 86400


@pytest.fixture
def repo(tmp_path):
    r = SqliteReportRepo(tmp_path / "t.db")
    yield r
    r.close()


@pytest.fixture
def app(repo):
    a = create_app(Settings(_env_file=None, USE_FAKE_REDIS=True))
    a.state.repo = repo
    a.state.clock = lambda: NOW
    return a


async def _ins(repo, created_at):
    await repo.insert_report(
        session_id="s",
        nickname="a",
        location_hint_masked="",
        text_masked="***",
        result={"summary_line": "x", "board_callout": "y", "gear_props": []},
        weather_mood="MILD_OK",
        is_fallback=False,
        safety_flag=False,
        created_at=created_at,
    )


async def test_delete_older_than_boundary(repo):
    cutoff = NOW - 7 * DAY
    await _ins(repo, cutoff - 1)  # 7일 + 1초 → 삭제
    await _ins(repo, cutoff)  # 정확히 7일 → 유지
    await _ins(repo, NOW)
    assert await repo.delete_older_than(cutoff) == 1
    assert len(await repo.recent_reports(10)) == 2


async def test_purge_uses_clock_and_retention(app, repo):
    await _ins(repo, NOW - 7 * DAY - 1)
    await _ins(repo, NOW - 7 * DAY)
    assert await purge_expired_reports(app, 7) == 1
    assert await purge_expired_reports(app, 7) == 0


@pytest.mark.parametrize("days", [0, -1])
async def test_purge_disabled(app, repo, days):
    await _ins(repo, 1)
    assert await purge_expired_reports(app, days) == 0
    assert len(await repo.recent_reports(10)) == 1
