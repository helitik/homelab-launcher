import logging
import os

from sqlalchemy import inspect, text

from .config import ICONS_DIR
from .database import engine

logger = logging.getLogger(__name__)


def migrate_database():
    """Idempotent migration: transition from category (string) to category_id (FK)."""
    inspector = inspect(engine)

    if "items" not in inspector.get_table_names():
        return

    columns = {col["name"] for col in inspector.get_columns("items")}

    with engine.begin() as conn:
        # Add category_id column if missing
        if "category_id" not in columns:
            logger.info("Adding column category_id to items")
            conn.execute(text("ALTER TABLE items ADD COLUMN category_id INT NULL"))

        # Drop old category string column if it still exists
        if "category" in columns:
            logger.info("Dropping old column category from items")
            conn.execute(text("ALTER TABLE items DROP COLUMN category"))

        # Add FK constraint if not present
        existing_fks = inspector.get_foreign_keys("items")
        has_fk = any(
            fk.get("referred_table") == "categories" and "category_id" in fk.get("constrained_columns", [])
            for fk in existing_fks
        )
        if not has_fk and "category_id" in columns or "category_id" not in columns:
            # Re-inspect after potential ALTER
            inspector2 = inspect(engine)
            columns2 = {col["name"] for col in inspector2.get_columns("items")}
            fks2 = inspector2.get_foreign_keys("items")
            has_fk2 = any(
                fk.get("referred_table") == "categories" and "category_id" in fk.get("constrained_columns", [])
                for fk in fks2
            )
            if "category_id" in columns2 and not has_fk2:
                logger.info("Adding FK constraint on items.category_id -> categories.id")
                conn.execute(text(
                    "ALTER TABLE items ADD CONSTRAINT fk_items_category "
                    "FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL"
                ))

    logger.info("Migration complete")


def migrate_icons():
    """Idempotent migration: transition from icon (string) to icon_id (FK)."""
    inspector = inspect(engine)

    if "items" not in inspector.get_table_names():
        return

    columns = {col["name"] for col in inspector.get_columns("items")}

    # Already migrated: icon_id exists and icon doesn't
    if "icon_id" in columns and "icon" not in columns:
        logger.info("Icons migration already complete")
        return

    # Nothing to migrate: neither column exists (shouldn't happen)
    if "icon" not in columns and "icon_id" not in columns:
        logger.info("No icon column found, skipping icons migration")
        return

    with engine.begin() as conn:
        # Ensure icons table exists
        if "icons" not in inspector.get_table_names():
            logger.info("Creating icons table")
            conn.execute(text(
                "CREATE TABLE icons ("
                "  id INT AUTO_INCREMENT PRIMARY KEY,"
                "  name VARCHAR(100) NOT NULL,"
                "  filename VARCHAR(255) NOT NULL UNIQUE"
                ")"
            ))

        # Populate icons table from ICONS_DIR
        icon_count = conn.execute(text("SELECT COUNT(*) FROM icons")).scalar()
        if icon_count == 0 and os.path.isdir(ICONS_DIR):
            logger.info("Populating icons table from disk")
            for fname in sorted(os.listdir(ICONS_DIR)):
                fpath = os.path.join(ICONS_DIR, fname)
                if os.path.isfile(fpath):
                    name_part = os.path.splitext(fname)[0].replace('-', ' ').replace('_', ' ').title()
                    conn.execute(
                        text("INSERT INTO icons (name, filename) VALUES (:name, :filename)"),
                        {"name": name_part, "filename": fname},
                    )

        # Add icon_id column if missing
        if "icon_id" not in columns:
            logger.info("Adding column icon_id to items")
            conn.execute(text("ALTER TABLE items ADD COLUMN icon_id INT NULL"))

        # Map existing icon strings to icon_id
        if "icon" in columns:
            logger.info("Mapping icon filenames to icon_id")
            conn.execute(text(
                "UPDATE items SET icon_id = (SELECT id FROM icons WHERE icons.filename = items.icon)"
            ))

            # Check for unmapped items
            null_count = conn.execute(text("SELECT COUNT(*) FROM items WHERE icon_id IS NULL")).scalar()
            if null_count > 0:
                logger.warning(f"{null_count} item(s) have NULL icon_id after migration")

            # Make icon_id NOT NULL
            logger.info("Making icon_id NOT NULL")
            conn.execute(text("ALTER TABLE items MODIFY COLUMN icon_id INT NOT NULL"))

            # Add FK constraint
            logger.info("Adding FK constraint on items.icon_id -> icons.id")
            conn.execute(text(
                "ALTER TABLE items ADD CONSTRAINT fk_items_icon "
                "FOREIGN KEY (icon_id) REFERENCES icons(id) ON DELETE RESTRICT"
            ))

            # Drop old icon column
            logger.info("Dropping old column icon from items")
            conn.execute(text("ALTER TABLE items DROP COLUMN icon"))

    logger.info("Icons migration complete")


def migrate_icon_nullable():
    """Idempotent migration: make icon_id nullable with ON DELETE SET NULL."""
    inspector = inspect(engine)

    if "items" not in inspector.get_table_names():
        return

    columns = {col["name"]: col for col in inspector.get_columns("items")}
    if "icon_id" not in columns:
        return

    # Check if icon_id is already nullable
    if columns["icon_id"].get("nullable") is True:
        # Also verify FK is SET NULL
        fks = inspector.get_foreign_keys("items")
        icon_fk = next(
            (fk for fk in fks if "icon_id" in fk.get("constrained_columns", [])),
            None,
        )
        if icon_fk is None or icon_fk.get("options", {}).get("ondelete") == "SET NULL":
            logger.info("icon_id nullable migration already complete")
            return

    with engine.begin() as conn:
        # Drop existing FK constraint
        fks = inspector.get_foreign_keys("items")
        for fk in fks:
            if "icon_id" in fk.get("constrained_columns", []):
                fk_name = fk.get("name")
                if fk_name:
                    logger.info(f"Dropping FK constraint {fk_name}")
                    conn.execute(text(f"ALTER TABLE items DROP FOREIGN KEY {fk_name}"))

        # Modify column to be nullable
        logger.info("Making icon_id nullable")
        conn.execute(text("ALTER TABLE items MODIFY COLUMN icon_id INT NULL"))

        # Recreate FK with ON DELETE SET NULL
        logger.info("Adding FK constraint on items.icon_id -> icons.id with ON DELETE SET NULL")
        conn.execute(text(
            "ALTER TABLE items ADD CONSTRAINT fk_items_icon "
            "FOREIGN KEY (icon_id) REFERENCES icons(id) ON DELETE SET NULL"
        ))

    logger.info("icon_id nullable migration complete")
