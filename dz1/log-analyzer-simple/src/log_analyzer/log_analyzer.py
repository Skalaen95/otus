"""Анализатор access-логов nginx."""

import argparse
import gzip
import json
import logging
import os
import re
import shutil
import statistics
import sys
from collections import namedtuple
from datetime import datetime
from string import Template

import structlog

# В имени файла должны быть дата и, необязательно, расширение .gz.
LOG_NAME_RE = re.compile(r"nginx-access-ui\.log-(\d{8})(\.gz)?")

LogFile = namedtuple("LogFile", ["path", "date", "extension"])

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))

# Настройки по умолчанию.
config = {
    "LOG_DIR": "./logs",
    "REPORT_DIR": "./reports",
    "REPORT_SIZE": 1000,
    "LOG_FILE": None,
    "REPORT_TEMPLATE": os.path.join(PACKAGE_DIR, "templates", "report.html"),
    "TABLESORTER_JS": os.path.join(
        PACKAGE_DIR, "templates", "jquery.tablesorter.min.js"
    ),
}


def find_latest_log(log_dir):
    """Возвращает лог с самой поздней датой в имени или None."""

    if not os.path.isdir(log_dir):
        return None

    latest_log = None

    for filename in os.listdir(log_dir):
        path = os.path.join(log_dir, filename)
        match = LOG_NAME_RE.fullmatch(filename)

        if not os.path.isfile(path) or match is None:
            continue

        try:
            log_date = datetime.strptime(match.group(1), "%Y%m%d")
        except ValueError:
            # Отбрасываем несуществующие даты, например 20230230.
            continue

        if latest_log is None or log_date > latest_log.date:
            latest_log = LogFile(
                path=path,
                date=log_date,
                extension=match.group(2) or "",
            )

    return latest_log


def load_config(config_path, default_config):
    """Читает JSON и переопределяет им настройки по умолчанию."""

    with open(config_path, encoding="utf-8") as config_file:
        file_config = json.load(config_file)

    if not isinstance(file_config, dict):
        raise ValueError("В конфиге должен быть JSON-объект")

    runtime_config = default_config.copy()
    runtime_config.update(file_config)
    return runtime_config


def configure_logging(log_file):
    """Настраивает вывод structlog в JSON: в stdout или в файл."""

    logging_options = {
        "level": logging.INFO,
        "format": "%(message)s",
        "force": True,
    }

    if log_file:
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        logging_options.update(filename=log_file, encoding="utf-8")
    else:
        logging_options["stream"] = sys.stdout

    logging.basicConfig(**logging_options)
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )
    return structlog.get_logger()


def parse_log(log_file):
    """Генератор: построчно возвращает пары (url, request_time)."""

    open_function = gzip.open if log_file.extension == ".gz" else open

    with open_function(log_file.path, "rt", encoding="utf-8", errors="replace") as log:
        for line in log:
            try:
                request = line.split('"')[1]
                request_parts = request.split()
                request_time = float(line.split()[-1])
            except (IndexError, ValueError):
                continue

            if len(request_parts) != 3 or request_time < 0:
                continue

            url = request_parts[1]
            yield url, request_time


def calculate_statistics(entries, report_size):
    """Считает метрики и оставляет URL с наибольшим time_sum."""

    urls = {}
    total_count = 0
    total_time = 0.0

    for url, request_time in entries:
        urls.setdefault(url, []).append(request_time)
        total_count += 1
        total_time += request_time

    sorted_urls = sorted(urls.items(), key=lambda item: sum(item[1]), reverse=True)
    selected_urls = sorted_urls[:report_size]

    report = []

    for url, times in selected_urls:
        count = len(times)
        time_sum = sum(times)

        if total_time > 0:
            time_perc = 100 * time_sum / total_time
        else:
            time_perc = 0.0

        row = {
            "url": url,
            "count": count,
            "count_perc": round(100 * count / total_count, 3),
            "time_sum": round(time_sum, 3),
            "time_perc": round(time_perc, 3),
            "time_avg": round(time_sum / count, 3),
            "time_max": round(max(times), 3),
            "time_med": round(statistics.median(times), 3),
        }
        report.append(row)

    return report


def render_report(runtime_config, report_path, table):
    """Подставляет JSON в шаблон и записывает HTML-отчёт."""

    os.makedirs(runtime_config["REPORT_DIR"], exist_ok=True)

    javascript_source = runtime_config["TABLESORTER_JS"]
    javascript_name = os.path.basename(javascript_source)
    javascript_destination = os.path.join(runtime_config["REPORT_DIR"], javascript_name)
    shutil.copyfile(javascript_source, javascript_destination)

    with open(runtime_config["REPORT_TEMPLATE"], encoding="utf-8") as template_file:
        template = Template(template_file.read())

    table_json = json.dumps(table, ensure_ascii=False)
    html = template.safe_substitute(table_json=table_json)

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(html)


def run(runtime_config, logger):
    """Выполняет обработку одного самого свежего лога."""

    latest_log = find_latest_log(runtime_config["LOG_DIR"])

    # Отсутствие логов — нормальная ситуация, поэтому ошибки здесь нет.
    if latest_log is None:
        logger.info("no_logs_found", log_dir=runtime_config["LOG_DIR"])
        return

    report_name = "report-{}.html".format(latest_log.date.strftime("%Y.%m.%d"))
    report_path = os.path.join(runtime_config["REPORT_DIR"], report_name)

    logger.info("log_processing_started", log=latest_log.path)

    entries = parse_log(latest_log)
    table = calculate_statistics(entries, runtime_config["REPORT_SIZE"])
    render_report(runtime_config, report_path, table)

    logger.info("report_created", report=report_path, urls_in_report=len(table))


def main(argv=None):
    """Читает аргументы, запускает обработку и возвращает код завершения."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args(argv)

    try:
        runtime_config = load_config(args.config, config)
    except (OSError, ValueError) as error:
        logger = configure_logging(None)
        logger.error("config_load_failed", error=str(error))
        return 1

    try:
        logger = configure_logging(runtime_config["LOG_FILE"])
    except Exception:
        # Если файл логирования недоступен, пробуем написать ошибку в stdout.
        logger = configure_logging(None)
        logger.exception("logging_setup_failed")
        return 1

    try:
        run(runtime_config, logger)
        return 0
    except KeyboardInterrupt:
        logger.error("interrupted", exc_info=True)
        return 130
    except Exception:
        logger.exception("unexpected_error")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
