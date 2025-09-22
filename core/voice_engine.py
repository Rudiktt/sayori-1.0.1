import logging
import time
from pathlib import Path
from typing import Dict, Optional
import simpleaudio as sa
import platform
from dataclasses import dataclass
from pydub import AudioSegment
from pydub.playback import play
import sys
import os

# Добавляем FFmpeg в PATH (если установлен в стандартное расположение)
if platform.system() == "Windows":
    ffmpeg_path = r"C:\FFmpeg\bin"
    if os.path.exists(ffmpeg_path):
        os.environ["PATH"] += os.pathsep + ffmpeg_path

@dataclass
class Sound:
    path: Path
    duration: float = 0.0
    is_wav: bool = True

class VoiceEngine:
    def __init__(self, config: dict):
        """
        Улучшенный голосовой движок с поддержкой WAV/MP3.
        
        :param config: Конфиг с путями к звукам
        """
        self._setup_logging(config.get("debug", False))
        self.sounds_root = Path(config["paths"]["sounds"])
        self._loaded_sounds: Dict[str, Sound] = {}
        self._current_play_obj: Optional[sa.PlayObject] = None
        self._preload_sounds()

    def _setup_logging(self, debug: bool):
        """Настройка логирования"""
        self.logger = logging.getLogger(self.__class__.__name__)
        level = logging.DEBUG if debug else logging.INFO
        self.logger.setLevel(level)
        
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - [%(levelname)s] - %(message)s'
        ))
        self.logger.addHandler(handler)

    def _preload_sounds(self):
        """Загрузка звуков с автоматическим определением формата"""
        self.logger.info(f"Поиск звуков в: {self.sounds_root}")
        self.logger.info(f"Абсолютный путь: {self.sounds_root.absolute()}")
        
        try:
            self.sounds_root.mkdir(exist_ok=True, parents=True)
            supported_formats = [".wav", ".mp3"]
            
            for file in self.sounds_root.rglob("*"):
                if file.suffix.lower() not in supported_formats:
                    continue
                    
                sound_id = str(file.relative_to(self.sounds_root)).replace("\\", "/")[:-4]
                self.logger.debug(f"Обработка файла: {file.name}")
                
                try:
                    # Для всех форматов используем pydub для определения длительности
                    audio = AudioSegment.from_file(str(file))
                    duration = len(audio) / 1000.0  # pydub возвращает в ms
                    
                    self._loaded_sounds[sound_id] = Sound(
                        path=file,
                        duration=duration,
                        is_wav=(file.suffix.lower() == ".wav")
                    )
                    
                    self.logger.info(f"Успешно загружен звук: {sound_id} ({file.suffix})")
                    
                except Exception as e:
                    self.logger.error(f"Ошибка загрузки {file.name}: {e}")

            self.logger.info(f"Успешно загружено звуков: {len(self._loaded_sounds)}")
            
        except Exception as e:
            self.logger.critical(f"Фатальная ошибка загрузки звуков: {e}")
            raise

    def play(self, sound_id: str, blocking: bool = False) -> bool:
        """
        Воспроизведение звука с автоматическим определением формата
        
        :param sound_id: Идентификатор звука (например "system/hi")
        :param blocking: Блокировать выполнение до конца воспроизведения
        :return: Успешность операции
        """
        if sound_id not in self._loaded_sounds:
            self.logger.error(f"Звук '{sound_id}' не найден")
            # Попробуем найти похожий звук
            similar = [s for s in self._loaded_sounds.keys() if sound_id in s]
            if similar:
                self.logger.warning(f"Найден похожий звук: {similar[0]}")
                sound_id = similar[0]
            else:
                return False

        sound = self._loaded_sounds[sound_id]
        
        try:
            self.stop()  # Останавливаем текущее воспроизведение
            
            if sound.is_wav:
                # Воспроизведение WAV через simpleaudio (если поддерживается)
                try:
                    wave_obj = sa.WaveObject.from_wave_file(str(sound.path))
                    self._current_play_obj = wave_obj.play()
                    self.logger.info(f"Воспроизводится WAV: {sound_id}")
                except Exception as e:
                    self.logger.warning(f"Ошибка simpleaudio, использую pydub: {e}")
                    play(AudioSegment.from_wav(str(sound.path)))
            else:
                # Воспроизведение MP3 через pydub
                audio = AudioSegment.from_file(str(sound.path))
                play(audio)
                self.logger.info(f"Воспроизводится MP3: {sound_id}")
            
            if blocking:
                time.sleep(sound.duration + 0.1)  # Простой способ ожидания
            
            return True
            
        except Exception as e:
            self.logger.error(f"Ошибка воспроизведения {sound_id}: {e}")
            return False

    def stop(self):
        """Остановка текущего воспроизведения (только для WAV через simpleaudio)"""
        if self._current_play_obj and self._current_play_obj.is_playing():
            self._current_play_obj.stop()
            self._current_play_obj = None
            self.logger.debug("Воспроизведение остановлено")

    def is_playing(self) -> bool:
        """Проверка, идет ли воспроизведение (только для simpleaudio)"""
        return self._current_play_obj is not None and self._current_play_obj.is_playing()

    def get_loaded_sounds(self) -> list:
        """Получить список загруженных звуков"""
        return list(self._loaded_sounds.keys())

    def get_sound_duration(self, sound_id: str) -> Optional[float]:
        """Получить длительность звука в секундах"""
        if sound_id in self._loaded_sounds:
            return self._loaded_sounds[sound_id].duration
        return None


if __name__ == "__main__":
    # Тестовый конфиг
    TEST_CONFIG = {
        "paths": {
            "sounds": "./sounds"
        },
        "debug": True
    }
    
    # Настройка логирования
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - [%(levelname)s] - %(message)s'
    )
    
    print("\n=== Тест VoiceEngine ===")
    try:
        engine = VoiceEngine(TEST_CONFIG)
        print("Загружены звуки:", engine.get_loaded_sounds())
        
        if engine.get_loaded_sounds():
            test_sound = engine.get_loaded_sounds()[0]
            print(f"\nТестируем воспроизведение: {test_sound}")
            print(f"Длительность: {engine.get_sound_duration(test_sound):.2f} сек")
            engine.play(test_sound, blocking=True)
            print("Тест завершен успешно!")
        else:
            print("Нет звуков для тестирования. Добавьте файлы в sounds/")
            
    except Exception as e:
        print(f"Ошибка при тестировании: {e}")