import argparse
import asyncio
from pathlib import Path

from sqlalchemy import text

from database import DatabaseConfigurationError, get_engine, init_db


async def check_connection(seed: bool = False) -> int:
    print("Проверка подключения к PostgreSQL...", flush=True)
    engine = None
    try:
        engine = get_engine()
        async with engine.connect() as connection:
            result = await connection.scalar(text("SELECT 1"))
        if result != 1:
            raise RuntimeError("Неожиданный результат SELECT 1")
        print(f"Подключение успешно. Результат SELECT 1: {result}")

        await init_db()
        print("Таблица tasks готова.")
        async with engine.begin() as connection:
            if seed:
                await connection.execute(text("LOCK TABLE tasks IN SHARE ROW EXCLUSIVE MODE"))
                seed_sql = Path(__file__).with_name("seed_tasks.sql").read_text(encoding="utf-8")
                inserted = await connection.execute(text(seed_sql))
                print(f"Добавлено учебных задач: {inserted.rowcount}")
            count = await connection.scalar(text("SELECT count(*) FROM tasks"))
        print(f"Всего задач в PostgreSQL: {count}")
        print("Все проверки пройдены.")
        return 0
    except DatabaseConfigurationError as error:
        print(f"Ошибка конфигурации: {error}")
        return 1
    except Exception as error:
        print(f"Проверка завершилась ошибкой ({type(error).__name__}).")
        print("Проверьте URI, пароль базы, доступность проекта и выбранный режим подключения.")
        return 1
    finally:
        if engine is not None:
            await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Проверка соединения и таблицы PostgreSQL")
    parser.add_argument("--seed", action="store_true", help="добавить восемь учебных задач")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(check_connection(seed=args.seed)))
