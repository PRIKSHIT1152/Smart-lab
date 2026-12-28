import argparse
import sqlite3
import shutil
from pathlib import Path
from datetime import datetime


ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "smart_lab.db"
BACKUP_DIR = ROOT / "backups"


def audit(conn):
    cur = conn.cursor()

    print("\n===== PRE-MIGRATION AUDIT =====")

    required_tables = [
        "labs", "users", "patients", "lab_tests",
        "bookings", "booking_items", "test_parameters"
    ]

    existing = {
        row[0] for row in cur.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
    }

    missing = set(required_tables) - existing
    if missing:
        raise RuntimeError(f"Missing tables: {sorted(missing)}")

    for table in required_tables:
        count = cur.execute(
            f'SELECT COUNT(*) FROM "{table}"'
        ).fetchone()[0]
        print(f"{table}: {count}")

    # Check NULL tenant IDs
    for table in ["patients", "lab_tests", "bookings"]:
        nulls = cur.execute(
            f'SELECT COUNT(*) FROM "{table}" WHERE lab_id IS NULL'
        ).fetchone()[0]

        if nulls:
            raise RuntimeError(
                f"{table} contains {nulls} NULL lab_id records."
            )

    # Check booking-patient ownership
    mismatch = cur.execute("""
        SELECT COUNT(*)
        FROM bookings b
        LEFT JOIN patients p ON p.id = b.patient_id
        WHERE p.id IS NULL OR b.lab_id != p.lab_id
    """).fetchone()[0]

    if mismatch:
        raise RuntimeError(
            f"Booking-patient mismatch: {mismatch}"
        )

    # Check booking-user ownership
    mismatch = cur.execute("""
        SELECT COUNT(*)
        FROM bookings b
        LEFT JOIN users u ON u.id = b.created_by
        WHERE u.id IS NULL
           OR u.lab_id IS NULL
           OR b.lab_id != u.lab_id
    """).fetchone()[0]

    if mismatch:
        raise RuntimeError(
            f"Booking-user mismatch: {mismatch}"
        )

    # Check booking-item ownership
    mismatch = cur.execute("""
        SELECT COUNT(*)
        FROM booking_items bi
        LEFT JOIN bookings b ON b.id = bi.booking_id
        LEFT JOIN lab_tests t ON t.id = bi.test_id
        WHERE b.id IS NULL
           OR t.id IS NULL
           OR b.lab_id != t.lab_id
    """).fetchone()[0]

    if mismatch:
        raise RuntimeError(
            f"Booking-item mismatch: {mismatch}"
        )

    # Check duplicate test codes inside a lab
    duplicates = cur.execute("""
        SELECT lab_id, test_code, COUNT(*)
        FROM lab_tests
        GROUP BY lab_id, test_code
        HAVING COUNT(*) > 1
    """).fetchall()

    if duplicates:
        raise RuntimeError(
            f"Duplicate test codes within a lab: {duplicates}"
        )

    # Check duplicate booking codes inside a lab
    duplicates = cur.execute("""
        SELECT lab_id, booking_code, COUNT(*)
        FROM bookings
        GROUP BY lab_id, booking_code
        HAVING COUNT(*) > 1
    """).fetchall()

    if duplicates:
        raise RuntimeError(
            f"Duplicate booking codes within a lab: {duplicates}"
        )

    print("\nAUDIT PASSED")


def create_triggers(conn):
    triggers = [

        # Patients must always belong to a lab.
        """
        CREATE TRIGGER IF NOT EXISTS trg_patients_lab_insert
        BEFORE INSERT ON patients
        FOR EACH ROW
        WHEN NEW.lab_id IS NULL
        BEGIN
            SELECT RAISE(ABORT, 'Patient lab_id is required');
        END
        """,

        """
        CREATE TRIGGER IF NOT EXISTS trg_patients_lab_update
        BEFORE UPDATE OF lab_id ON patients
        FOR EACH ROW
        WHEN NEW.lab_id IS NULL
        BEGIN
            SELECT RAISE(ABORT, 'Patient lab_id is required');
        END
        """,

        # Tests must always belong to a lab.
        """
        CREATE TRIGGER IF NOT EXISTS trg_tests_lab_insert
        BEFORE INSERT ON lab_tests
        FOR EACH ROW
        WHEN NEW.lab_id IS NULL
        BEGIN
            SELECT RAISE(ABORT, 'Test lab_id is required');
        END
        """,

        """
        CREATE TRIGGER IF NOT EXISTS trg_tests_lab_update
        BEFORE UPDATE OF lab_id ON lab_tests
        FOR EACH ROW
        WHEN NEW.lab_id IS NULL
        BEGIN
            SELECT RAISE(ABORT, 'Test lab_id is required');
        END
        """,

        # Booking, patient and creator must belong to same lab.
        """
        CREATE TRIGGER IF NOT EXISTS trg_bookings_tenant_insert
        BEFORE INSERT ON bookings
        FOR EACH ROW
        BEGIN
            SELECT CASE
                WHEN NEW.lab_id IS NULL
                THEN RAISE(ABORT, 'Booking lab_id is required')
            END;

            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1 FROM patients
                    WHERE id = NEW.patient_id
                      AND lab_id = NEW.lab_id
                )
                THEN RAISE(ABORT, 'Patient does not belong to booking lab')
            END;

            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1 FROM users
                    WHERE id = NEW.created_by
                      AND lab_id = NEW.lab_id
                )
                THEN RAISE(ABORT, 'User does not belong to booking lab')
            END;
        END
        """,

        """
        CREATE TRIGGER IF NOT EXISTS trg_bookings_tenant_update
        BEFORE UPDATE OF lab_id, patient_id, created_by ON bookings
        FOR EACH ROW
        BEGIN
            SELECT CASE
                WHEN NEW.lab_id IS NULL
                THEN RAISE(ABORT, 'Booking lab_id is required')
            END;

            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1 FROM patients
                    WHERE id = NEW.patient_id
                      AND lab_id = NEW.lab_id
                )
                THEN RAISE(ABORT, 'Patient does not belong to booking lab')
            END;

            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1 FROM users
                    WHERE id = NEW.created_by
                      AND lab_id = NEW.lab_id
                )
                THEN RAISE(ABORT, 'User does not belong to booking lab')
            END;
        END
        """,

        # Booking item, parent booking and test must share the same lab.
        """
        CREATE TRIGGER IF NOT EXISTS trg_booking_items_tenant_insert
        BEFORE INSERT ON booking_items
        FOR EACH ROW
        BEGIN
            SELECT CASE
                WHEN NEW.lab_id IS NULL
                THEN RAISE(ABORT, 'Booking item lab_id is required')
            END;

            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1
                    FROM bookings b
                    JOIN lab_tests t ON t.id = NEW.test_id
                    WHERE b.id = NEW.booking_id
                      AND b.lab_id = NEW.lab_id
                      AND t.lab_id = NEW.lab_id
                )
                THEN RAISE(ABORT, 'Booking item tenant mismatch')
            END;
        END
        """,

        """
        CREATE TRIGGER IF NOT EXISTS trg_booking_items_tenant_update
        BEFORE UPDATE OF booking_id, test_id, lab_id ON booking_items
        FOR EACH ROW
        BEGIN
            SELECT CASE
                WHEN NEW.lab_id IS NULL
                THEN RAISE(ABORT, 'Booking item lab_id is required')
            END;

            SELECT CASE
                WHEN NOT EXISTS (
                    SELECT 1
                    FROM bookings b
                    JOIN lab_tests t ON t.id = NEW.test_id
                    WHERE b.id = NEW.booking_id
                      AND b.lab_id = NEW.lab_id
                      AND t.lab_id = NEW.lab_id
                )
                THEN RAISE(ABORT, 'Booking item tenant mismatch')
            END;
        END
        """
    ]

    for sql in triggers:
        conn.execute(sql)


def migrate():
    if not DB_PATH.exists():
        raise RuntimeError(f"Database not found: {DB_PATH}")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    # Open database and run pre-migration checks.
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys=ON")

    try:
        audit(conn)

        columns = {
            row[1] for row in conn.execute(
                "PRAGMA table_info('booking_items')"
            )
        }

        print("\n===== MIGRATION START =====")

        # Add booking_items.lab_id if it does not exist.
        conn.execute("BEGIN IMMEDIATE")

        if "lab_id" not in columns:
            conn.execute("""
                ALTER TABLE booking_items
                ADD COLUMN lab_id INTEGER REFERENCES labs(id)
            """)
            print("Added booking_items.lab_id")
        else:
            print("booking_items.lab_id already exists")

        # Fill lab_id using the parent booking.
        conn.execute("""
            UPDATE booking_items
            SET lab_id = (
                SELECT b.lab_id
                FROM bookings b
                WHERE b.id = booking_items.booking_id
            )
            WHERE lab_id IS NULL
        """)

        missing = conn.execute("""
            SELECT COUNT(*)
            FROM booking_items
            WHERE lab_id IS NULL
        """).fetchone()[0]

        if missing:
            raise RuntimeError(
                f"{missing} booking items have NULL lab_id"
            )

        # Remove old global unique indexes.
        conn.execute("DROP INDEX IF EXISTS ix_lab_tests_test_code")
        conn.execute("DROP INDEX IF EXISTS ix_bookings_booking_code")

        # Create per-lab unique indexes.
        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            uq_lab_tests_lab_test_code
            ON lab_tests (lab_id, test_code)
        """)

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            uq_bookings_lab_booking_code
            ON bookings (lab_id, booking_code)
        """)

        # Useful lookup index.
        conn.execute("""
            CREATE INDEX IF NOT EXISTS
            ix_booking_items_lab_id
            ON booking_items (lab_id)
        """)

        create_triggers(conn)

        # Final checks before commit.
        foreign_errors = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_errors:
            raise RuntimeError(
                f"Foreign key violations: {foreign_errors}"
            )

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError(
                f"Integrity check failed: {integrity}"
            )

        conn.commit()

        print("\n===== MIGRATION SUCCESS =====")
        print("booking_items.lab_id added and populated.")
        print("Per-lab unique indexes created.")
        print("Tenant validation triggers created.")
        print("Foreign key check: OK")
        print("Integrity check: OK")

        print("\n===== FINAL RECORD COUNTS =====")
        for table in [
            "labs", "users", "patients", "lab_tests",
            "test_parameters", "bookings", "booking_items"
        ]:
            count = conn.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]
            print(f"{table}: {count}")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply migration after creating backup"
    )
    args = parser.parse_args()

    if not args.apply:
        conn = sqlite3.connect(DB_PATH)
        try:
            audit(conn)
            print("\nCHECK ONLY: No database changes made.")
        finally:
            conn.close()
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = BACKUP_DIR / f"before_tenant_constraints_{timestamp}.db"

    # SQLite online backup before migration.
    source = sqlite3.connect(DB_PATH)
    backup = sqlite3.connect(backup_path)

    try:
        source.backup(backup)
    finally:
        backup.close()
        source.close()

    print(f"Backup created: {backup_path}")

    try:
        migrate()
    except Exception:
        print("\nMIGRATION FAILED. Transaction rolled back.")
        print(f"Backup is available at: {backup_path}")
        raise


if __name__ == "__main__":
    main()
