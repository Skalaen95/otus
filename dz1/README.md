# Анализатор логов nginx

Скрипт находит самый свежий access-лог nginx по дате в имени файла, рассчитывает статистику по URL и создаёт HTML-отчёт. Поддерживаются обычные файлы и архивы `.gz`.

Для каждого URL в отчёт попадают:

- `count` — количество запросов;
- `count_perc` — доля запросов в процентах;
- `time_sum` — суммарное время обработки;
- `time_perc` — доля суммарного времени в процентах;
- `time_avg` — среднее время;
- `time_max` — максимальное время;
- `time_med` — медиана.

## Проверка на Windows

Ниже приведены команды для PowerShell в Windows 10/11. Все команды проекта нужно выполнять из его корневого каталога — там, где находятся `pyproject.toml`, `Makefile` и `config.json`.

```powershell
cd C:\path\to\log-analyzer-simple
```

### 1. Проверить Python

Требуется Python 3.11 или новее.

```powershell
py --version
py -m pip --version
```

### 2. Установить Poetry

Если Poetry уже установлен, этот шаг можно пропустить. Один из вариантов установки — через `pipx`:

Закройте и заново откройте PowerShell, затем выполните:

```powershell
pipx install poetry
poetry --version
```

### 3. Установить Make

Этот шаг нужен только для запуска через `make`. Если Make не нужен, переходите к разделу «Проверка без Make».

При установленном Chocolatey выполните в PowerShell с правами администратора:

```powershell
choco install make -y
```

После установки заново откройте терминал и проверьте команду:

```powershell
make --version
```

### 4. Установить зависимости

Чтобы виртуальное окружение создавалось в каталоге `.venv` внутри проекта, один раз выполните:

```powershell
poetry config virtualenvs.in-project true
```

Затем установите зависимости:

```powershell
make install
```

Эквивалент без Make:

```powershell
poetry install
```

### 5. Запустить обработку примера

```powershell
make example
$LASTEXITCODE
```

Код `0` означает успешное завершение. В консоли должны появиться JSON-сообщения `log_processing_started` и `report_created`.

Проверьте созданные файлы:

```powershell
Test-Path .\examples\reports\report-2023.06.30.html
Test-Path .\examples\reports\jquery.tablesorter.min.js
```

Обе команды должны вывести `True`. Отчёт можно открыть в браузере:

```powershell
Invoke-Item .\examples\reports\report-2023.06.30.html
```

При повторном запуске отчёт создаётся заново.

### 6. Запустить тесты и проверки качества

```powershell
make test
make coverage
make ci
```

- `make test` запускает тесты pytest;
- `make coverage` дополнительно показывает покрытие кода;
- `make ci` последовательно запускает Ruff, Black, isort, mypy и pytest.

Проверка считается успешной, если все команды завершились с кодом `0`, тесты прошли, а линтеры не сообщили об ошибках.

Для автоматического форматирования файлов используется отдельная команда:

```powershell
make format
```

Полный аналог `make ci` — выполнить по очереди:

```powershell
poetry run ruff check .
poetry run black --check .
poetry run isort --check-only .
poetry run mypy
poetry run pytest
```

Если какая-либо команда сообщила об ошибке, следующие проверки можно не запускать до её исправления.

## Запуск со своими логами

1. Поместите логи в каталог `logs` в корне проекта.
2. Проверьте настройки в `config.json`.
3. Выполните `make run` или `poetry run log-analyzer --config config.json`.

Поддерживаемые имена файлов:

```text
nginx-access-ui.log-20170630
nginx-access-ui.log-20170630.gz
```

Скрипт выбирает файл с самой поздней датой в имени. Дата изменения файла на диске не используется. Если подходящих логов нет, в журнал записывается событие `no_logs_found`, а скрипт завершается без ошибки.

Другой конфигурационный файл можно передать через `--config`:

```powershell
poetry run log-analyzer --config .\examples\config.json
```

## Конфигурация

```json
{
  "LOG_DIR": "./logs",
  "REPORT_DIR": "./reports",
  "REPORT_SIZE": 1000,
  "LOG_FILE": null
}
```

- `LOG_DIR` — каталог с логами;
- `REPORT_DIR` — каталог для отчётов;
- `REPORT_SIZE` — максимальное количество URL в отчёте;
- `LOG_FILE` — путь к JSON-журналу или `null` для вывода в консоль.

Файл конфигурации может содержать только изменяемые параметры. Например:

```json
{"REPORT_SIZE": 10}
```

Относительные пути разрешаются от текущего рабочего каталога, поэтому проект следует запускать из его корня.

## Pre-commit

При необходимости установите Git hooks и запустите их для всех файлов:

```powershell
poetry run pre-commit install
poetry run pre-commit run --all-files
```

Тот же набор основных проверок запускается в GitHub Actions.