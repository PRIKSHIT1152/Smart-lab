from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datetime import datetime
import sqlite3

from sqlalchemy import text

from app.database import Base, engine
from app.models import Sample, SampleItem, SampleStatusHistory


DB_PATH = Path(r"C:\SmartLab\smart_lab.db")
BACKUP_DIR = Path(r"C:\SmartLab\backups")

TABLES = [
    Sample.__table__,
    SampleItem.__table__,
    SampleStatusHistory.__table__,
]

TRIGGERS = [
    """
    CREATE TRIGGER trg_samples_tenant_insert
    BEFORE INSERT ON samples
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM bookings b
            WHERE b.id = NEW.booking_id AND b.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample booking tenant mismatch') END;

        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.created_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample creator tenant mismatch') END;

        SELECT CASE WHEN NEW.collected_by IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.collected_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample collector tenant mismatch') END;

        SELECT CASE WHEN NEW.received_by IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.received_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample receiver tenant mismatch') END;

        SELECT CASE WHEN NEW.recollected_from_sample_id IS NOT NULL
            AND NOT EXISTS (
                SELECT 1 FROM samples old
                WHERE old.id = NEW.recollected_from_sample_id
                  AND old.lab_id = NEW.lab_id
                  AND old.booking_id = NEW.booking_id
                  AND old.status = 'rejected'
            )
        THEN RAISE(ABORT, 'Invalid recollection source') END;
    END
    """,
    """
    CREATE TRIGGER trg_samples_tenant_update
    BEFORE UPDATE ON samples
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM bookings b
            WHERE b.id = NEW.booking_id AND b.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample booking tenant mismatch') END;

        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.created_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample creator tenant mismatch') END;

        SELECT CASE WHEN NEW.collected_by IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.collected_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample collector tenant mismatch') END;

        SELECT CASE WHEN NEW.received_by IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.received_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample receiver tenant mismatch') END;

        SELECT CASE WHEN NEW.recollected_from_sample_id IS NOT NULL
            AND NOT EXISTS (
                SELECT 1 FROM samples old
                WHERE old.id = NEW.recollected_from_sample_id
                  AND old.lab_id = NEW.lab_id
                  AND old.booking_id = NEW.booking_id
                  AND old.status = 'rejected'
            )
        THEN RAISE(ABORT, 'Invalid recollection source') END;
    END
    """,
    """
    CREATE TRIGGER trg_samples_prevent_lab_reassignment
    BEFORE UPDATE OF lab_id ON samples
    WHEN OLD.lab_id IS NOT NEW.lab_id
    BEGIN
        SELECT RAISE(ABORT, 'Sample lab reassignment is forbidden');
    END
    """,
    """
    CREATE TRIGGER trg_sample_items_tenant_insert
    BEFORE INSERT ON sample_items
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1
            FROM samples s
            JOIN booking_items bi ON bi.id = NEW.booking_item_id
            WHERE s.id = NEW.sample_id
              AND s.lab_id = NEW.lab_id
              AND bi.lab_id = NEW.lab_id
              AND bi.booking_id = s.booking_id
              AND LOWER(TRIM(bi.sample_type)) = LOWER(TRIM(s.sample_type))
        ) THEN RAISE(ABORT, 'Sample item tenant, booking or type mismatch') END;
    END
    """,
    """
    CREATE TRIGGER trg_sample_items_tenant_update
    BEFORE UPDATE ON sample_items
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1
            FROM samples s
            JOIN booking_items bi ON bi.id = NEW.booking_item_id
            WHERE s.id = NEW.sample_id
              AND s.lab_id = NEW.lab_id
              AND bi.lab_id = NEW.lab_id
              AND bi.booking_id = s.booking_id
              AND LOWER(TRIM(bi.sample_type)) = LOWER(TRIM(s.sample_type))
        ) THEN RAISE(ABORT, 'Sample item tenant, booking or type mismatch') END;
    END
    """,
    """
    CREATE TRIGGER trg_sample_items_prevent_lab_reassignment
    BEFORE UPDATE OF lab_id ON sample_items
    WHEN OLD.lab_id IS NOT NEW.lab_id
    BEGIN
        SELECT RAISE(ABORT, 'Sample item lab reassignment is forbidden');
    END
    """,
    """
    CREATE TRIGGER trg_sample_history_tenant_insert
    BEFORE INSERT ON sample_status_history
    BEGIN
        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM samples s
            WHERE s.id = NEW.sample_id AND s.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample history tenant mismatch') END;

        SELECT CASE WHEN NOT EXISTS (
            SELECT 1 FROM users u
            WHERE u.id = NEW.changed_by AND u.lab_id = NEW.lab_id
        ) THEN RAISE(ABORT, 'Sample history user tenant mismatch') END;
    END
    """,
    """
    CREATE TRIGGER trg_sample_history_no_update
    BEFORE UPDATE ON sample_status_history
    BEGIN
        SELECT RAISE(ABORT, 'Sample status history is append-only');
    END
    """,
    """
    CREATE TRIGGER trg_sample_history_no_delete
    BEFORE DELETE ON sample_status_history
    BEGIN
        SELECT RAISE(ABORT, 'Sample status history cannot be deleted');
    END
    """,
]


def main():
    if not DB_PATH.exists():
        raise SystemExit(f"STOP: Database not found: {DB_PATH}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # Preflight: ensure required parent tables and columns exist.
    with sqlite3.connect(str(DB_PATH)) as check_conn:
        existing = {
            row[0] for row in check_conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

        required = {"labs", "users", "bookings", "booking_items"}
        missing = required - existing
        if missing:
            raise SystemExit(f"STOP: Missing parent tables: {sorted(missing)}")

        for table in ("bookings", "booking_items", "users"):
            cols = {
                row[1] for row in check_conn.execute(
                    f"PRAGMA table_info({table})"
                )
            }
            if "lab_id" not in cols:
                raise SystemExit(f"STOP: {table}.lab_id is missing")

        if "sample_type" not in {
            row[1] for row in check_conn.execute(
                "PRAGMA table_info(booking_items)"
            )
        }:
            raise SystemExit("STOP: booking_items.sample_type is missing")

        sample_tables = {"samples", "sample_items", "sample_status_history"}
        already = sample_tables & existing
        if already:
            raise SystemExit(
                f"STOP: Sample tables already exist: {sorted(already)}"
            )

        integrity = check_conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise SystemExit(f"STOP: Database integrity failed: {integrity}")

        fk_errors = check_conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise SystemExit(f"STOP: Existing foreign key errors: {fk_errors}")

    # Create a consistent SQLite backup before changing anything.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"before_sample_migration_{timestamp}.db"

    source = sqlite3.connect(str(DB_PATH))
    backup = sqlite3.connect(str(backup_path))
    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()

    print("Backup created:", backup_path)

    # Create tables, indexes and triggers inside one transaction.
    with engine.begin() as conn:
        Base.metadata.create_all(bind=conn, tables=TABLES)

        for trigger_sql in TRIGGERS:
            conn.exec_driver_sql(trigger_sql)

        # Verify the new schema before transaction commit.
        for table in ("samples", "sample_items", "sample_status_history"):
            result = conn.execute(
                text(
                    "SELECT name FROM sqlite_master "
                    "WHERE type='table' AND name=:name"
                ),
                {"name": table},
            ).fetchone()

            if not result:
                raise RuntimeError(f"Migration verification failed: {table}")

        trigger_count = conn.execute(
            text(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' "
                "AND name LIKE 'trg_sample%'"
            )
        ).scalar_one()

        if trigger_count != len(TRIGGERS):
            raise RuntimeError(
                f"Expected {len(TRIGGERS)} sample triggers, found {trigger_count}"
            )

        integrity = conn.exec_driver_sql("PRAGMA integrity_check").scalar_one()
        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")

        fk_errors = conn.exec_driver_sql(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if fk_errors:
            raise RuntimeError(f"Foreign key check failed: {fk_errors}")

    print("\nSUCCESS: Sample Collection database migration completed.")
    print("Created tables: samples, sample_items, sample_status_history")
    print("Created sample triggers:", len(TRIGGERS))
    print("Database integrity: OK")
    print("Foreign key errors: 0")
    print("Backup:", backup_path)


if __name__ == "__main__":
    main()
