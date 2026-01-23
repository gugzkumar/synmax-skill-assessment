"""Shared database utilities for well data management."""

import sqlite3
from pathlib import Path
from contextlib import contextmanager
from typing import Generator, Dict

from common.models import WellData

# Database schema definition mapping field names to SQLite types
WELLS_SCHEMA = {
    "api": "TEXT PRIMARY KEY",
    "operator": "TEXT",
    "status": "TEXT",
    "well_type": "TEXT",
    "work_type": "TEXT",
    "directional_status": "TEXT",
    "multi_lateral": "TEXT",
    "mineral_owner": "TEXT",
    "surface_owner": "TEXT",
    "surface_location": "TEXT",
    "gl_elevation": "REAL",
    "kb_elevation": "REAL",
    "df_elevation": "REAL",
    "single_multiple_completion": "TEXT",
    "potash_waiver": "TEXT",
    "spud_date": "DATE",
    "last_inspection": "DATE",
    "true_vertical_depth": "REAL",
    "latitude": "REAL",
    "longitude": "REAL",
    "coordinate_reference_system": "TEXT",
    "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
}


def build_create_table_sql(table_name: str, schema: Dict[str, str]) -> str:
    """Build a CREATE TABLE statement from a schema dictionary."""
    columns = [f"{col_name} {col_type}" for col_name, col_type in schema.items()]
    return f"CREATE TABLE IF NOT EXISTS {table_name} ({', '.join(columns)})"


def build_insert_sql(table_name: str, schema: Dict[str, str]) -> tuple[str, list[str]]:
    """
    Build an INSERT OR REPLACE statement from a schema dictionary.
    
    Returns:
        Tuple of (SQL statement, list of column names in order)
    """
    # Exclude the created_at timestamp as it's auto-generated
    columns = [col for col in schema.keys() if col != "created_at"]
    placeholders = ", ".join(["?"] * len(columns))
    column_list = ", ".join(columns)
    sql = f"INSERT OR REPLACE INTO {table_name} ({column_list}) VALUES ({placeholders})"
    return sql, columns


def init_database(db_path: str | Path = './database/wells.db') -> sqlite3.Connection:
    """Initialize SQLite database and create wells table if it doesn't exist."""
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # Build and execute the CREATE TABLE statement programmatically
    create_table_sql = build_create_table_sql("wells", WELLS_SCHEMA)
    cursor.execute(create_table_sql)

    conn.commit()
    return conn


def bulk_insert_well_data(conn: sqlite3.Connection, data_list: list[WellData]) -> None:
    """Bulk insert well data into the database."""
    if not data_list:
        print("No data to insert")
        return

    cursor = conn.cursor()

    # Build the INSERT statement programmatically
    insert_sql, column_order = build_insert_sql("wells", WELLS_SCHEMA)

    # Prepare data tuples, ensuring values match the column order from the schema
    values = []
    for data in data_list:
        row = tuple(getattr(data, col, None) for col in column_order)
        values.append(row)

    cursor.executemany(insert_sql, values)
    conn.commit()
    print(f"✓ Bulk inserted {len(data_list)} well records into database")


@contextmanager
def get_db_connection(db_path: str | Path = './database/wells.db') -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager for database connections.
    Ensures connections are properly closed even if errors occur.
    """
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row  # Access columns by name
    try:
        yield conn
    finally:
        conn.close()
