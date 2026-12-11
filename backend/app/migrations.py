import re
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session


def _migrate_sqlite_users_table(engine: Engine) -> None:
    """
    Safely rebuild the SQLite `users` table if `role` is constrained to < 50 chars
    (e.g. VARCHAR(15) from earlier enum sizes) or if `must_change_password` is missing.
    Preserves all rows, IDs, timestamps, and foreign-key integrity.
    """
    with engine.connect() as conn:
        ddl_row = conn.execute(
            text("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'")
        ).fetchone()
        if not ddl_row or not ddl_row[0]:
            return
        ddl = ddl_row[0]

        insp = inspect(engine)
        cols = {c["name"] for c in insp.get_columns("users")}
        has_must_change = "must_change_password" in cols

        role_match = re.search(r"\brole\s+VARCHAR\((\d+)\)", ddl, re.IGNORECASE)
        role_too_narrow = bool(role_match and int(role_match.group(1)) < 50)

        if not role_too_narrow and has_must_change:
            return

        if not has_must_change and not role_too_narrow:
            conn.execute(
                text(
                    "ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT 0"
                )
            )
            conn.commit()
            return

        # Full safe table rebuild using raw DBAPI connection so PRAGMA foreign_keys=OFF
        # is applied cleanly outside any SQLAlchemy-managed transaction.
        raw_conn = engine.raw_connection()
        try:
            cur = raw_conn.cursor()
            cur.execute("PRAGMA foreign_keys=OFF")
            cur.execute("BEGIN")
            try:
                cur.execute(
                    """
                    CREATE TABLE users_migrated (
                        id INTEGER NOT NULL,
                        university_id INTEGER NOT NULL,
                        email VARCHAR(255) NOT NULL,
                        password_hash VARCHAR(255) NOT NULL,
                        full_name VARCHAR(150) NOT NULL,
                        role VARCHAR(50) NOT NULL,
                        is_active BOOLEAN NOT NULL,
                        is_demo BOOLEAN NOT NULL,
                        must_change_password BOOLEAN NOT NULL DEFAULT 0,
                        last_login_at DATETIME,
                        created_at DATETIME NOT NULL,
                        updated_at DATETIME NOT NULL,
                        PRIMARY KEY (id),
                        CONSTRAINT uq_user_university_email UNIQUE (university_id, email),
                        FOREIGN KEY(university_id) REFERENCES universities (id) ON DELETE CASCADE
                    )
                    """
                )
                must_change_expr = "must_change_password" if has_must_change else "0"
                cur.execute(
                    f"""
                    INSERT INTO users_migrated (
                        id, university_id, email, password_hash, full_name, role,
                        is_active, is_demo, must_change_password, last_login_at,
                        created_at, updated_at
                    )
                    SELECT
                        id, university_id, email, password_hash, full_name, role,
                        is_active, is_demo, {must_change_expr}, last_login_at,
                        created_at, updated_at
                    FROM users
                    """
                )
                cur.execute("DROP TABLE users")
                cur.execute("ALTER TABLE users_migrated RENAME TO users")
                cur.execute("CREATE INDEX IF NOT EXISTS ix_users_id ON users (id)")
                cur.execute("CREATE INDEX IF NOT EXISTS ix_users_email ON users (email)")
                cur.execute(
                    "CREATE INDEX IF NOT EXISTS ix_users_university_id ON users (university_id)"
                )
                cur.execute("CREATE INDEX IF NOT EXISTS ix_users_role ON users (role)")
                cur.execute(
                    "CREATE INDEX IF NOT EXISTS ix_users_university_role ON users (university_id, role)"
                )
                raw_conn.commit()
            except Exception:
                raw_conn.rollback()
                raise
            finally:
                cur.execute("PRAGMA foreign_keys=ON")

            fk_violations = cur.execute("PRAGMA foreign_key_check").fetchall()
            if fk_violations:
                raise RuntimeError(
                    f"Foreign key check failed after users migration: {fk_violations}"
                )
        finally:
            raw_conn.close()


def _migrate_non_sqlite_users_table(engine: Engine) -> None:
    insp = inspect(engine)
    cols = {c["name"] for c in insp.get_columns("users")}
    with engine.begin() as conn:
        if "must_change_password" not in cols:
            conn.execute(
                text(
                    "ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE"
                )
            )
        conn.execute(text("ALTER TABLE users ALTER COLUMN role TYPE VARCHAR(50)"))


def _migrate_staff_profiles_table(engine: Engine) -> None:
    insp = inspect(engine)
    if "staff_profiles" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("staff_profiles")}
    if "department_id" not in cols:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE staff_profiles ADD COLUMN department_id INTEGER REFERENCES support_categories(id) ON DELETE SET NULL"
                )
            )
            conn.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_staff_profiles_department_id ON staff_profiles (department_id)"
                )
            )


def _backfill_staff_departments(engine: Engine) -> None:
    from app.models import StaffProfile, SupportCategory, SupportProvider

    with Session(engine) as db:
        profiles = db.query(StaffProfile).filter(StaffProfile.department_id.is_(None)).all()
        if not profiles:
            return
        cats = db.query(SupportCategory).all()
        by_uni_name = {(c.university_id, c.name.strip().lower()): c for c in cats}
        changed = False
        for sp in profiles:
            if sp.support_provider and sp.support_provider.primary_category_id:
                sp.department_id = sp.support_provider.primary_category_id
                cat = db.query(SupportCategory).filter(SupportCategory.id == sp.department_id).first()
                if cat and not sp.department_name:
                    sp.department_name = cat.name
                changed = True
                continue
            if sp.department_name:
                match = by_uni_name.get((sp.university_id, sp.department_name.strip().lower()))
                if match:
                    sp.department_id = match.id
                    changed = True
        if changed:
            db.commit()


def run_safe_migrations(engine: Engine) -> None:
    insp = inspect(engine)
    tables = set(insp.get_table_names())
    if "users" in tables:
        if engine.dialect.name == "sqlite":
            _migrate_sqlite_users_table(engine)
        else:
            _migrate_non_sqlite_users_table(engine)
    if "staff_profiles" in tables:
        _migrate_staff_profiles_table(engine)
    if {"staff_profiles", "support_categories"}.issubset(tables):
        _backfill_staff_departments(engine)
