import sys
from pathlib import Path

# Настройка путей
PROJECT_ROOT = Path(__file__).parent
sys.path.append(str(PROJECT_ROOT))

from core.voice_engine import VoiceEngine

# Тестовый конфиг (если не хотите использовать основной config.py)
TEST_CONFIG = {
    "paths": {
        "sounds": str(PROJECT_ROOT / "sounds")
    }
}

if __name__ == "__main__":
    engine = VoiceEngine(TEST_CONFIG)
    print("Загружены звуки:", engine.get_loaded_sounds())
    engine.play("system/startup", blocking=True)