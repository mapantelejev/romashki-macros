"""
Локальная система конфигурации для макроса parts_painting.
Сохраняет настройки в %APPDATA%/PartsPainting/cfg.json
"""

import os
import json


def get_config_folder() -> str:
    """Возвращает путь к папке конфигурации."""
    appdata = os.environ.get('APPDATA', '')
    if not appdata:
        # Fallback для Linux/Mac
        home = os.path.expanduser('~')
        return os.path.join(home, '.config', 'PartsPainting')
    
    return os.path.join(appdata, 'PartsPainting')


def get_config_filepath() -> str:
    """Возвращает полный путь к файлу конфигурации."""
    return os.path.join(get_config_folder(), 'cfg.json')


def ensure_config_folder():
    """Создаёт папку конфигурации, если она не существует."""
    folder = get_config_folder()
    os.makedirs(folder, exist_ok=True)


def load_config() -> dict:
    """Загружает конфигурацию из файла."""
    filepath = get_config_filepath()
    
    if not os.path.exists(filepath):
        return get_default_config()
    
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # Проверяем структуру
        if not isinstance(config, dict):
            return get_default_config()
        
        return config
    except Exception as e:
        print(f"Ошибка загрузки конфига: {e}")
        return get_default_config()


def save_config(config: dict):
    """Сохраняет конфигурацию в файл."""
    ensure_config_folder()
    filepath = get_config_filepath()
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print(f"Конфигурация сохранена: {filepath}")


def get_default_config() -> dict:
    """Возвращает конфигурацию по умолчанию."""
    from core_lite import DEFAULT_PAINT, pretty_print_color
    
    return {
        "paints_list": [
            ["Стандартная краска", DEFAULT_PAINT],
        ],
        "do_paint_children": False,
    }


# ============================================================================
# Singleton объект конфигурации
# ============================================================================

class Config:
    def __init__(self):
        self._config = None
        self._initialized = False
    
    def init(self):
        """Инициализирует конфигурацию."""
        if self._initialized:
            return
        
        self._config = load_config()
        
        # Применяем значения по умолчанию для отсутствующих ключей
        default = get_default_config()
        for key, value in default.items():
            if key not in self._config:
                self._config[key] = value
        
        self._initialized = True
    
    def get(self, key: str, default=None):
        """Получает значение из конфигурации."""
        if not self._initialized:
            self.init()
        return self._config.get(key, default)
    
    def set(self, key: str, value):
        """Устанавливает значение в конфигурации."""
        if not self._initialized:
            self.init()
        self._config[key] = value
    
    def save(self):
        """Сохраняет конфигурацию на диск."""
        if not self._initialized:
            self.init()
        save_config(self._config)
    
    def reset(self):
        """Сбрасывает конфигурацию к значениям по умолчанию."""
        self._config = get_default_config()
        self.save()


# Глобальный singleton
config = Config()


if __name__ == "__main__":
    # Тест
    config.init()
    print("Папка конфигурации:", get_config_folder())
    print("Файл конфигурации:", get_config_filepath())
    print("Текущий конфиг:", config._config)
    
    config.save()
