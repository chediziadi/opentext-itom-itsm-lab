
from sqlalchemy import text

from app.database import engine


columns = {
    "smax_sync_status": "VARCHAR(30) NOT NULL DEFAULT 'PENDING'",
    "smax_incident_id": "VARCHAR(100)",
    "smax_last_error": "TEXT",
    "smax_sync_attempts": "INTEGER NOT NULL DEFAULT 0",
    "smax_last_synced_at": "DATETIME"
}


with engine.begin() as connection:

    existing_columns = {
        row[1]
        for row in connection.execute(
            text("PRAGMA table_info(incidents)")
        )
    }

    for column_name, column_definition in columns.items():

        if column_name not in existing_columns:

            connection.execute(
                text(
                    f"ALTER TABLE incidents "
                    f"ADD COLUMN {column_name} {column_definition}"
                )
            )

            print(f"Added column: {column_name}")

        else:
            print(f"Already exists: {column_name}")


print("SMAX synchronization database migration completed.")
