import sqlite3
from pathlib import Path
from datetime import datetime

from app.database import engine


def get_database_path():
    database = engine.url.database

    if not database or database == ":memory:":
        raise RuntimeError("A persistent SQLite database is required.")

    path = Path(database)

    if not path.is_absolute():
        path = Path(__file__).resolve().parents[1] / path

    return path.resolve()


def create_backup(db_path):
    backup_dir = db_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"before_multilab_{stamp}.db"

    with sqlite3.connect(str(db_path)) as source:
        with sqlite3.connect(str(backup_path)) as destination:
            source.backup(destination)

            result = destination.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            if result != "ok":
                raise RuntimeError(f"Backup check failed: {result}")

    return backup_path


def migrate():
    db_path = get_database_path()

    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    print("Database:", db_path)

    backup_path = create_backup(db_path)
    print("Backup created:", backup_path)

    connection = sqlite3.connect(
        str(db_path),
        timeout=30,
        isolation_level=None
    )

    try:
        connection.execute("PRAGMA foreign_keys=OFF")
        connection.execute("BEGIN IMMEDIATE")

        required_tables = {
            "users",
            "patients",
            "lab_tests",
            "bookings",
            "booking_items",
            "test_parameters"
        }

        existing_tables = {
            row[0] for row in connection.execute("""
                SELECT name
                FROM sqlite_master
                WHERE type='table'
            """).fetchall()
        }

        missing = required_tables - existing_tables

        if missing:
            raise RuntimeError(
                f"Required tables missing: {sorted(missing)}"
            )

        # Central Lab registry
        connection.execute("""
            CREATE TABLE IF NOT EXISTS labs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lab_code VARCHAR(30) NOT NULL UNIQUE,
                name VARCHAR(150) NOT NULL,
                owner_name VARCHAR(120),
                phone VARCHAR(20),
                email VARCHAR(150),
                address TEXT,
                logo_path VARCHAR(500),
                is_active BOOLEAN NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create the default tenant for existing records
        connection.execute("""
            INSERT OR IGNORE INTO labs (lab_code, name)
            VALUES ('SMARTLAB-001', 'Smart Lab')
        """)

        lab_id = connection.execute("""
            SELECT id FROM labs
            WHERE lab_code = 'SMARTLAB-001'
        """).fetchone()[0]

        # Add tenant ownership to existing main tables
        tenant_tables = [
            "users",
            "patients",
            "lab_tests",
            "bookings"
        ]

        for table in tenant_tables:
            columns = {
                row[1] for row in connection.execute(
                    f'PRAGMA table_info("{table}")'
                ).fetchall()
            }

            if "lab_id" not in columns:
                connection.execute(
                    f'''
                    ALTER TABLE "{table}"
                    ADD COLUMN lab_id INTEGER REFERENCES labs(id)
                    '''
                )

            connection.execute(
                f'UPDATE "{table}" SET lab_id = ? WHERE lab_id IS NULL',
                (lab_id,)
            )

        # Existing admin accounts remain with the existing Smart Lab.
        # The dedicated Super Admin account will be created separately.
        connection.execute("""
            UPDATE users
            SET role = 'lab_admin'
            WHERE role = 'admin'
        """)

        # Tenant lookup indexes
        for table in tenant_tables:
            connection.execute(
                f'''
                CREATE INDEX IF NOT EXISTS
                "ix_{table}_lab_id"
                ON "{table}" (lab_id)
                '''
            )

        connection.execute("COMMIT")

        connection.execute("PRAGMA foreign_keys=ON")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")

        if foreign_key_errors:
            raise RuntimeError(
                f"Foreign key errors found: {foreign_key_errors[:5]}"
            )

        print("\nMULTI-LAB FOUNDATION MIGRATION SUCCESS")
        print("Default Lab ID:", lab_id)
        print("Default Lab: Smart Lab")
        print("Database integrity:", integrity)
        print("Foreign key check: OK")

        for table in tenant_tables:
            total = connection.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]

            unassigned = connection.execute(
                f'SELECT COUNT(*) FROM "{table}" WHERE lab_id IS NULL'
            ).fetchone()[0]

            print(
                f"{table}: {total} records | "
                f"Unassigned: {unassigned}"
            )

        print("\nExisting user roles:")
        print(connection.execute("""
            SELECT role, COUNT(*)
            FROM users
            GROUP BY role
        """).fetchall())

    except Exception:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    migrate()