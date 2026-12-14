import logging
import re

from app.main import _setup_log_timestamps


def test_root_handler_adds_timestamp_once():
    _setup_log_timestamps()
    _setup_log_timestamps()
    marked = [h for h in logging.getLogger().handlers if getattr(h, "_wc_ts", False)]
    assert len(marked) == 1
    rec = logging.LogRecord(
        "app.x", logging.WARNING, __file__, 1, "vLLM 헬스 확인 실패: %s", ("ConnectTimeout",), None
    )
    line = marked[0].format(rec)
    ts = r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} "
    assert re.match(ts + r"WARNING app\.x: vLLM 헬스 확인 실패: ConnectTimeout$", line)
