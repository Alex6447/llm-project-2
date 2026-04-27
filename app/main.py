import asyncio
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from aiogram import Bot, Dispatcher

from app.config import Settings
from app.bot.handlers import router as bot_router
from app.storage.db import init_schema
from app.rag.index import initialize_sample_data


def _load_log_tools():
    module_path = Path(__file__).resolve().parent / "log-tools.py"
    spec = spec_from_file_location("log_tools", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Failed to load log-tools.py module spec")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[assignment]
    return module


async def main() -> None:
    settings = Settings()
    log_tools = _load_log_tools()
    logger = log_tools.setup_logging(settings.LOG_LEVEL, settings.LOG_FILE_PATH)
    logger.info("bot_starting", extra={"event": "bot_starting"})

    # DB schema
    init_schema()
    
    # Initialize RAG with sample data
    initialize_sample_data()

    dp = Dispatcher()
    dp.include_router(bot_router)
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())


