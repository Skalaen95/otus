import gzip
import json
from copy import deepcopy
from datetime import datetime
from unittest.mock import Mock

import pytest

from log_analyzer.log_analyzer import (
    LogFile,
    calculate_statistics,
    config,
    find_latest_log,
    load_config,
    main,
    parse_log,
    run,
)

VALID_LINE = (
    "127.0.0.1 - - [30/Jun/2017:10:00:01 +0300] "
    '"GET /catalog HTTP/1.1" 200 512 "-" "Mozilla/5.0" 0.125\n'
)


def test_find_latest_log(tmp_path):
    (tmp_path / "nginx-access-ui.log-20170629").touch()
    (tmp_path / "nginx-access-ui.log-20170630.gz").touch()
    (tmp_path / "nginx-access-ui.log-20170701.bz2").touch()
    (tmp_path / "another-service.log").touch()

    result = find_latest_log(tmp_path)

    assert result.path == str(tmp_path / "nginx-access-ui.log-20170630.gz")
    assert result.date == datetime(2017, 6, 30)
    assert result.extension == ".gz"


def test_find_latest_log_without_logs(tmp_path):
    assert find_latest_log(tmp_path) is None
    assert find_latest_log(tmp_path / "missing") is None


def test_load_config_combines_settings(tmp_path):
    defaults = deepcopy(config)
    config_path = tmp_path / "config.json"
    config_path.write_text('{"REPORT_SIZE": 25}', encoding="utf-8")

    result = load_config(config_path, defaults)

    assert result["REPORT_SIZE"] == 25
    assert result["LOG_DIR"] == defaults["LOG_DIR"]
    assert defaults["REPORT_SIZE"] == 1000


def test_load_config_rejects_broken_json(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text("{broken", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_config(config_path, deepcopy(config))


def test_parse_plain_log(tmp_path):
    path = tmp_path / "nginx-access-ui.log-20170630"
    path.write_text(VALID_LINE + "broken line\n", encoding="utf-8")
    log_file = LogFile(path, datetime(2017, 6, 30), "")

    assert list(parse_log(log_file)) == [("/catalog", 0.125)]


def test_parse_gzip_log(tmp_path):
    path = tmp_path / "nginx-access-ui.log-20170630.gz"
    with gzip.open(path, "wt", encoding="utf-8") as log:
        log.write(VALID_LINE)
    log_file = LogFile(path, datetime(2017, 6, 30), ".gz")

    assert list(parse_log(log_file)) == [("/catalog", 0.125)]


def test_calculate_statistics():
    entries = [("/a", 0.1), ("/a", 0.3), ("/b", 0.6)]

    rows = calculate_statistics(entries, report_size=100)

    assert [row["url"] for row in rows] == ["/b", "/a"]
    row_a = rows[1]
    assert row_a["count"] == 2
    assert row_a["count_perc"] == pytest.approx(66.667)
    assert row_a["time_sum"] == pytest.approx(0.4)
    assert row_a["time_perc"] == pytest.approx(40.0)
    assert row_a["time_avg"] == pytest.approx(0.2)
    assert row_a["time_max"] == pytest.approx(0.3)
    assert row_a["time_med"] == pytest.approx(0.2)


def test_report_size_limits_only_number_of_rows():
    entries = [("/a", 0.1), ("/a", 0.3), ("/b", 0.6)]

    rows = calculate_statistics(entries, report_size=1)

    assert len(rows) == 1
    assert rows[0]["url"] == "/b"
    # Знаменатель по-прежнему включает все три записи лога.
    assert rows[0]["count_perc"] == pytest.approx(33.333)


def test_zero_time_does_not_break_report():
    rows = calculate_statistics([("/a", 0.0)], report_size=100)

    assert rows[0]["time_perc"] == 0.0


def test_run_creates_html_report(tmp_path):
    logs = tmp_path / "logs"
    reports = tmp_path / "reports"
    logs.mkdir()
    (logs / "nginx-access-ui.log-20170630").write_text(VALID_LINE, encoding="utf-8")
    runtime_config = deepcopy(config)
    runtime_config.update(LOG_DIR=str(logs), REPORT_DIR=str(reports))

    run(runtime_config, Mock())

    report = reports / "report-2017.06.30.html"
    assert report.exists()
    assert "/catalog" in report.read_text(encoding="utf-8")
    assert (reports / "jquery.tablesorter.min.js").exists()


def test_main_returns_error_for_missing_config(tmp_path):
    assert main(["--config", str(tmp_path / "missing.json")]) == 1
