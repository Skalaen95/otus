import argparse
from pathlib import Path
import re
import os
import json
from pydantic import BaseModel

class Config(BaseModel):
    LOG_DIR: str = None
    REPORT_DIR: str = None
    REPORT_SIZE: int = 0

class ConfigError(Exception):
    """Базовая ошибка конфигурации"""
    pass

def find_latest_nginx_log_files(path):
    files = list(Path(path).glob('nginx_access_ui.log*'))
    if files:
        newest_file = max(files).name
        print(newest_file)
        return newest_file
    else:
        return 0


def get_newest_file(directory): # добавить слияние конфигов
    max_date = ""
    newest_file = None

    with os.scandir(directory) as it:
        for entry in it:
            if not entry.is_file():
                continue

            name = entry.name

            base_name = name[:-3] if name.endswith('.gz') else name
            if len(base_name) >= 8:
                date_str = base_name[-8:]

                if date_str.isdigit():
                    if date_str > max_date:
                        max_date = date_str
                        newest_file = name
    print(newest_file)
    return newest_file

def read_configs(config_path):
    # with open(default_config, "r") as default:
    #     config_default = Config(**json.load(default))
    #     print("hjkljkl", config_default.LOG_DIR)
    try:
        with open(config_path, "r") as conf:
            config = Config(**json.load(conf))
            print("jkljkl", config.LOG_DIR)
            return config
    except BaseException as e:
        raise ConfigError(f"Возникла ошибка с файлом конфигурации ", {config_path})






def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("-c", "--config", type=str, default="./conf/config.json", help="path to config file")
    print(parser.parse_args().config)
    return str(parser.parse_args().config)

def read_config(config_path):
    with open(config_path, "r") as f:
        pass


if __name__ == "__main__":
    config_path = parse_args()
    config_path_default = "./conf/config.json"
    if config_path == config_path_default:
        config = read_configs(config_path_default)
    else:
        config = read_configs(config_path_default)
        config_file_new = read_configs(config_path)
        current_data_new = config_file_new.model_dump()
        current_data = config.model_dump()
        for field_name, value in current_data.items():
            if value is None or value == 0:
                pass



    #print("hjhkjhkjhjk", config_file)
    get_newest_file("./nginx-logs")
    #find_latest_nginx_log_files("./nginx-logs")