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

def merge_configs(default_config, config_path):
    with open(default_config, "r") as default:
        config_default = Config(**json.load(default))
        print("hjkljkl", config_default.LOG_DIR)
    with open(config_path, "r") as conf:
        config_conf = Config(**json.load(conf))
        print("jkljkl", config_conf.LOG_DIR)





def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("-c", "--config", type=str, default="./conf/config.json", help="path to config file")
    print(parser.parse_args().config)
    return str(parser.parse_args().config)

def read_config(config_path):
    with open(config_path, "r") as f:
        pass


if __name__ == "__main__":
    config_file = parse_args()
    default_config = "./conf/config.json"
    merge_configs(default_config, config_file)
    get_newest_file("./nginx-logs")
    #find_latest_nginx_log_files("./nginx-logs")