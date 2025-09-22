import sys
import signal
import time
import logging
from pathlib import Path
from core.assistant import Assistant
from core.voice_recognizer import VoiceRecognizer
import config as cfg

# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(cfg.config["paths"]["logs"]),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("Main")

def main():
    logger.info("=" * 50)
    logger.info("Запуск Sayori - Упрощенная версия")
    logger.info("=" * 50)
    
    # Инициализация компонентов
    logger.info("Инициализация компонентов...")
    try:
        assistant = Assistant(cfg.config)
        voice_recognizer = VoiceRecognizer(cfg.config)
        logger.info("Компоненты инициализированы")
    except Exception as e:
        logger.exception(f"Ошибка инициализации: {e}")
        return
    
    # Регистрация обработчика Ctrl+C
    def signal_handler(sig, frame):
        logger.info("Получен сигнал завершения (Ctrl+C)")
        assistant.shutdown()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    wake_word = cfg.config.get("metadata", {}).get("wake_word", "сайори")
    logger.info(f"Ожидаю команды с триггером '{wake_word}'...")
    
    # Простейший бесконечный цикл
    iteration = 0
    while True:
        iteration += 1
        logger.debug(f"Итерация #{iteration} - ожидание команды")
        
        try:
            # Получение команды
            command = voice_recognizer.listen()
            logger.debug(f"Распознано: {command}")
            
            if command:
                # Проверка триггерного слова
                if wake_word.lower() in command.lower():
                    clean_cmd = command.replace(wake_word, "").strip()
                    if clean_cmd:
                        logger.info(f"Обработка команды: {clean_cmd}")
                        assistant.process_command(clean_cmd)
                    else:
                        logger.debug("Пустая команда после триггерного слова")
                else:
                    logger.debug("Триггерное слово не найдено")
            else:
                logger.debug("Команда не распознана")
            
            # Короткая пауза
            time.sleep(0.5)
            
        except Exception as e:
            logger.exception(f"Ошибка в основном цикле: {e}")
            time.sleep(1)

if __name__ == "__main__":
    try:
        logger.info("Запуск основной программы")
        main()
    except Exception as e:
        logger.exception(f"Критическая ошибка: {e}")
        sys.exit(1)