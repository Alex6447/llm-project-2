"""
Клиент для обработки голосовых сообщений (Speech-to-Text)
"""

import os
import time
import logging
from typing import Optional, Union
from pathlib import Path
import tempfile
import numpy as np

from .models import STTConfig, STTResult
from app.config import Settings

logger = logging.getLogger(__name__)


class STTClient:
    """Клиент для обработки голосовых сообщений"""
    
    def __init__(self, config: Optional[STTConfig] = None):
        self.config = config or STTConfig()
        self.settings = Settings()
        self._whisper_model = None
        
    def _get_whisper_model(self):
        """Ленивая загрузка модели Whisper"""
        if self._whisper_model is None:
            try:
                import whisper
                logger.info(f"Загружаем модель Whisper: {self.config.model_name}")
                self._whisper_model = whisper.load_model(self.config.model_name)
            except ImportError:
                raise ImportError(
                    "Whisper не установлен. Установите: pip install openai-whisper"
                )
            except Exception as e:
                logger.error(f"Ошибка загрузки модели Whisper: {e}")
                raise
        return self._whisper_model
    
    def _load_audio_with_librosa(self, audio_file_path: Union[str, Path]) -> np.ndarray:
        """Загружает аудио с помощью librosa"""
        try:
            import librosa
            logger.info(f"Загружаем аудио с помощью librosa: {audio_file_path}")
            audio, sr = librosa.load(str(audio_file_path), sr=16000)
            return audio
        except ImportError:
            raise ImportError("librosa не установлен. Установите: pip install librosa")
        except Exception as e:
            logger.error(f"Ошибка загрузки аудио с librosa: {e}")
            raise
    
    def transcribe_audio_file(self, audio_file_path: Union[str, Path]) -> STTResult:
        """Транскрибирует аудиофайл в текст"""
        start_time = time.time()
        
        try:
            # Преобразуем в абсолютный путь
            audio_file_path = Path(audio_file_path).resolve()
            logger.info(f"Обрабатываем файл по абсолютному пути: {audio_file_path}")
            
            # Проверяем существование файла
            if not audio_file_path.exists():
                logger.error(f"Файл не существует: {audio_file_path}")
                return STTResult(
                    text="",
                    error=f"Аудиофайл не найден: {audio_file_path}",
                    processing_time_ms=(time.time() - start_time) * 1000
                )
            
            # Проверяем размер файла
            file_size = audio_file_path.stat().st_size
            logger.info(f"Файл найден, размер: {file_size} байт")
            
            if file_size == 0:
                logger.error("Файл пустой")
                return STTResult(
                    text="",
                    error="Аудиофайл пустой",
                    processing_time_ms=(time.time() - start_time) * 1000
                )
            
            # Получаем длительность аудио (если возможно)
            duration_seconds = self._get_audio_duration(audio_file_path)
            
            # Загружаем аудио с помощью librosa
            audio = self._load_audio_with_librosa(audio_file_path)
            logger.info(f"Аудио загружено, длина: {len(audio)} сэмплов")
            
            # Транскрибируем с помощью Whisper
            model = self._get_whisper_model()
            
            logger.info(f"Начинаем транскрипцию аудио")
            result = model.transcribe(
                audio,
                language=self.config.language,
                task=self.config.task,
                temperature=self.config.temperature
            )
            
            processing_time_ms = (time.time() - start_time) * 1000
            logger.info(f"Транскрипция завершена за {processing_time_ms:.0f}мс")
            
            return STTResult(
                text=result.get("text", "").strip(),
                language=result.get("language"),
                confidence=result.get("confidence"),
                duration_seconds=duration_seconds,
                model_name=self.config.model_name,
                processing_time_ms=processing_time_ms,
                metadata=result
            )
            
        except Exception as e:
            logger.error(f"Ошибка транскрипции: {e}")
            return STTResult(
                text="",
                error=str(e),
                processing_time_ms=(time.time() - start_time) * 1000
            )
    
    def transcribe_audio_bytes(self, audio_bytes: bytes, file_extension: str = ".ogg", save_path: Optional[str] = None) -> STTResult:
        """Транскрибирует аудио из байтов"""
        file_path = None
        try:
            logger.info(f"Начинаем обработку аудио байтов: {len(audio_bytes)} байт")
            
            if save_path:
                # Сохраняем в указанный путь
                file_path = Path(save_path).resolve()
                logger.info(f"Сохраняем файл по абсолютному пути: {file_path}")
                
                # Создаем директорию если не существует
                file_path.parent.mkdir(parents=True, exist_ok=True)
                logger.info(f"Директория создана/проверена: {file_path.parent}")
                
                with open(file_path, 'wb') as f:
                    f.write(audio_bytes)
                
                # Проверяем, что файл создался
                if not file_path.exists():
                    raise Exception(f"Не удалось создать файл: {file_path}")
                
                file_size = file_path.stat().st_size
                logger.info(f"Аудио файл сохранен: {file_path}, размер: {file_size} байт")
            else:
                # Создаем временный файл
                with tempfile.NamedTemporaryFile(
                    suffix=file_extension, 
                    delete=False
                ) as temp_file:
                    temp_file.write(audio_bytes)
                    file_path = Path(temp_file.name).resolve()
                
                logger.info(f"Временный файл создан: {file_path}")
            
            # Проверяем существование файла перед транскрипцией
            if not file_path.exists():
                raise Exception(f"Файл не существует перед транскрипцией: {file_path}")
            
            # Транскрибируем файл
            result = self.transcribe_audio_file(file_path)
            return result
                    
        except Exception as e:
            logger.error(f"Ошибка обработки аудио байтов: {e}")
            return STTResult(
                text="",
                error=f"Ошибка обработки аудио: {e}"
            )
        finally:
            # Удаляем временный файл только если он не был сохранен постоянно
            if file_path and not save_path and file_path.exists():
                try:
                    file_path.unlink()
                    logger.info(f"Временный файл удален: {file_path}")
                except Exception as e:
                    logger.warning(f"Не удалось удалить временный файл {file_path}: {e}")
    
    def _get_audio_duration(self, audio_file_path: Union[str, Path]) -> Optional[float]:
        """Получает длительность аудиофайла"""
        try:
            import librosa
            duration = librosa.get_duration(path=str(audio_file_path))
            return duration
        except ImportError:
            logger.warning("librosa не установлен, длительность аудио не определена")
            return None
        except Exception as e:
            logger.warning(f"Не удалось определить длительность аудио: {e}")
            return None
    
    def get_supported_formats(self) -> list:
        """Возвращает список поддерживаемых форматов аудио"""
        return [".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm"]
    
    def is_format_supported(self, file_extension: str) -> bool:
        """Проверяет, поддерживается ли формат аудио"""
        return file_extension.lower() in self.get_supported_formats()


# Глобальный экземпляр клиента
stt_client = STTClient()
