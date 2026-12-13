"""Read-only database checks for Foodie's.

Run from the project root:
    python -m database.restaurent
"""

import sys

try:
    from sqlalchemy import inspect, text  # pyright: ignore[reportMissingImports]
    from sqlalchemy.exc import SQLAlchemyError  # pyright: ignore[reportMissingImports]
except ModuleNotFoundError:
    inspect = None
    text = None

    class SQLAlchemyError(Exception):
        pass


EXPECTED_TABLES = {
    "profiles",
    "customers",
    "menu_items",
    "orders",
    "order_items",
    "reservations",
    "payments",
}


def main() -> int:
    try:
        from database.database import engine
    except (RuntimeError, ValueError, SQLAlchemyError) as error:
        print(f"Database configuration could not be loaded ({type(error).__name__}).")
        print("Check DATABASE_URL in the .env file beside run.py.")
        return 1

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            print("PostgreSQL connection: OK")

            existing = set(
                inspect(connection).get_table_names(schema="public")
            )
            missing = sorted(EXPECTED_TABLES - existing)

            if missing:
                print("Missing tables: " + ", ".join(missing))
            else:
                print("All seven expected tables are present.")

            if "menu_items" in existing:
                menu_count = connection.execute(
                    text(
                        "SELECT COUNT(*) AS total, "
                        "COUNT(*) FILTER (WHERE available) AS available "
                        "FROM public.menu_items"
                    )
                ).mappings().one()

                print(f"Total menu items: {menu_count['total']}")
                print(f"Available menu items: {menu_count['available']}")

            return 1 if missing else 0

    except SQLAlchemyError as error:
        print(f"Database check failed ({type(error).__name__}).")
        print("Check connectivity, database permissions, and the menu_items schema.")
        return 1


if __name__ == "__main__":
    sys.exit(main())