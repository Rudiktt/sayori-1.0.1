import logging
import time
from pathlib import Path
from typing import Dict, Optional, Any, Tuple
from core.voice_engine import VoiceEngine
from core.audio_controller import AudioController
from core.mode_manager import ModeManager
import json
import config as cfg
import subprocess
import re
import pyautogui

class Assistant:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._setup_logging()
        self._init_components()
        self.commands = self._load_commands()
        self.logger.info("Ассистент инициализирован")
        
    def process_command(self, command: str):
        """Обработка голосовых команд"""
        if not command:
            return
            
        self.logger.info(f"Обработка команды: {command}")
        
        # Получаем только голосовые команды
        voice_commands = self.commands.get("voice_commands", {})
        
        # Ищем команду в конфигурации
        matched = False
        for category, commands in voice_commands.items():
            for pattern, config in commands.items():
                # Проверяем регулярные выражения
                if config.get("regex", False):
                    match = re.match(pattern, command)
                    if match:
                        self._execute_command(config, match.groups())
                        matched = True
                        return
                # Проверяем точное совпадение
                elif command == pattern:
                    self._execute_command(config)
                    matched = True
                    return
        
        # Если команда не найдена
        if not matched:
            self.logger.warning(f"Неизвестная команда: {command}")
            self.voice_engine.play("errors/unknown_command")
            self.print("Команда не распознана")

    def _execute_command(self, config: dict, params: Tuple = None):
        """Выполнение действия команды"""
        try:
            action = config["action"]
            # Подготовка параметров
            action_params = {}
            if "params" in config:
                for key, value in config["params"].items():
                    # Заменяем плейсхолдеры ($1, $2) на значения из regex
                    if isinstance(value, str) and params:
                        for i, param in enumerate(params):
                            value = value.replace(f"${i+1}", str(param))
                    action_params[key] = value
            
            # Выполнение действия
            if action == "greet":
                self._greet(config, params)
            elif action == "activate_mode":
                self._activate_mode(action_params)
            elif action == "set_volume":
                self._set_volume(action_params)
            elif action == "set_mute":
                self._set_mute(action_params)
            elif action == "volume_up":
                self._volume_up(action_params)
            elif action == "volume_down":
                self._volume_down(action_params)
            elif action == "system_reboot":
                self._system_reboot(action_params)
            elif action == "system_shutdown":
                self._system_shutdown(action_params)
            elif action == "show_help":
                self._show_help(action_params)
            elif action == "how_are_you":
                self._how_are_you(action_params)
            elif action == "media_pause":
                self._media_control("playpause")
            elif action == "media_play":
                self._media_control("playpause")  # Play/Pause - одна кнопка
            elif action == "media_next":
                self._media_control("next")
            elif action == "media_prev":
                self._media_control("prev")
            
            # Воспроизведение звука
            sound_id = config.get("sound", self.commands.get("metadata", {}).get("default_sound", ""))
            if sound_id:
                self.voice_engine.play(sound_id)
            
            # Вывод ответа
            response = config.get("response")
            if response:
                # Замена плейсхолдеров в ответе
                if params:
                    for i, param in enumerate(params):
                        response = response.replace(f"${i+1}", str(param))
                self.print(response)
                
        except Exception as e:
            self.logger.error(f"Ошибка выполнения команды: {e}")
            self.voice_engine.play("errors/error_1")
            
    def confirm_action(self, action: str):
        self.pending_action = action
        
    def process_confirmation(self, command: str):
        if "подтверждаю" in command and self.pending_action:
            if self.pending_action == "reboot":
                self._perform_reboot()
            elif self.pending_action == "shutdown":
                self._perform_shutdown()
            self.pending_action = None

    def _greet(self, config: dict, params: Tuple):
        """Приветствие (звук и ответ уже обрабатываются в _execute_command)"""
        pass  # Звук и ответ берутся из конфига команды

    def _activate_mode(self, params: Dict):
        """Активация режима"""
        mode_name = params["mode"]
        if self.modes.activate(mode_name):
            self.print(f"Активирую режим: {mode_name}")
        else:
            self.print(f"Режим '{mode_name}' не найден")
            self.voice_engine.play("errors/error_2")

    def _set_volume(self, params: Dict):
        """Установка громкости"""
        level = int(params["level"])
        self.audio.set_volume(level)
        self.print(f"Устанавливаю громкость: {level}%")

    def _set_mute(self, params: Dict):
        """Включение/выключение звука"""
        state = params.get("state", True)
        if state:
            success, _ = self.audio.mute()
            response = "Звук отключен" if success else "Ошибка отключения звука"
        else:
            success = self.audio.unmute()
            response = "Звук включен" if success else "Ошибка включения звука"
        self.print(response)

    def _volume_up(self, params: Dict):
        """Увеличение громкости"""
        new_vol = self.audio.volume_up()
        self.print(f"Увеличена громкость: {new_vol}%")

    def _volume_down(self, params: Dict):
        """Уменьшение громкости"""
        new_vol = self.audio.volume_down()
        self.print(f"Уменьшена громкость: {new_vol}%")

    def _system_reboot(self, params: Dict):
        """Перезагрузка системы (требует подтверждения)"""
        self.print("Перезагрузка системы требует подтверждения. Произнесите 'Сайори, подтверждаю'")
        self.voice_engine.play("system/warning")

    def _system_shutdown(self, params: Dict):
        """Выключение системы (требует подтверждения)"""
        self.print("Выключение системы требует подтверждения. Произнесите 'Сайори, подтверждаю'")
        self.voice_engine.play("system/warning")

    def _show_help(self, params: Dict):
        """Показать список команд"""
        commands_list = self.get_available_commands()
        help_text = "Доступные команды:\n"
        for category, cmds in commands_list.items():
            help_text += f"- {category}: {', '.join(cmds)}\n"
        self.print(help_text)

    def _how_are_you(self, params: Dict):
        """Проверка состояния ассистента"""
        self.print("Всё отлично, работаю в штатном режиме!")

    def _media_control(self, action: str):
        """Управление медиа-воспроизведением"""
        try:
            if action == "playpause":
                pyautogui.press('playpause')
                self.print("Управление воспроизведением")
            elif action == "next":
                pyautogui.press('nexttrack')
                self.print("Следующий трек")
            elif action == "prev":
                pyautogui.press('prevtrack')
                self.print("Предыдущий трек")
        except Exception as e:
            self.logger.error(f"Ошибка медиа-контроля: {e}")
            self.voice_engine.play("errors/error_1")

    def _setup_logging(self):
        """Настройка системы логирования"""
        self.logger = logging.getLogger(self.__class__.__name__)
        handler = logging.FileHandler(self.config["paths"]["logs"])
        handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def _init_components(self):
        """Инициализация компонентов с обработкой ошибок"""
        try:
            self.voice_engine = VoiceEngine(self.config)
            self.audio = AudioController(self.config)
            self.modes = ModeManager(
                self.config["paths"]["modes_config"],
                self.audio
            )
            self.logger.info("Компоненты загружены")
        except Exception as e:
            self.logger.critical(f"Ошибка инициализации: {e}")
            raise

    def _load_commands(self) -> Dict[str, Any]:
        """Загрузка команд из JSON с проверкой ошибок"""
        try:
            with open(self.config["paths"]["commands_config"], "r", encoding="utf-8") as f:
                commands = json.load(f)
                if "voice_commands" not in commands:
                    raise ValueError("Отсутствует раздел voice_commands")
                return commands
        except Exception as e:
            self.logger.error(f"Ошибка загрузки команд: {e}")
            return {"voice_commands": {}}

    def print(self, text: str):
        """Вывод текста в консоль"""
        print(f"Сайори: {text}")
        self.logger.info(text)

    def get_available_commands(self) -> Dict[str, list]:
        """Список доступных команд для помощи"""
        voice_commands = self.commands.get("voice_commands", {})
        return {
            category: list(commands.keys())
            for category, commands in voice_commands.items()
        }

    def shutdown(self):
        """Корректное завершение работы"""
        self.logger.info("Завершение работы ассистента")
        self.print("До свидания!")
        self.voice_engine.play("system/bye")

# Тест
if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    
    try:
        assistant = Assistant(cfg.config)
        print("Доступные команды:", assistant.get_available_commands())
        
        # Тест обработки команд
        test_commands = [
            "привет",
            "громкость 50",
            "тише",
            "пауза",
            "несуществующая команда"
        ]
        
        for cmd in test_commands:
            print(f"\nТест: '{cmd}'")
            assistant.process_command(cmd)
            
    except Exception as e:
        print(f"Ошибка теста: {e}", file=sys.stderr)