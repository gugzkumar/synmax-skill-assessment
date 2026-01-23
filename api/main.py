import sqlite3
from pathlib import Path
from contextlib import contextmanager
from typing import Generator

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

# Import shared model
from common.models import WellData

app = FastAPI(
    title="Well Data API",
    description="API to retrieve well data from SQLite database",
    version="1.0.0"
)

# Database path - relative to container's working directory
DB_PATH = Path("/app/database/wells.db")


@contextmanager
def get_db_connection() -> Generator[sqlite3.Connection, None, None]:
    """
    Context manager for database connections.
    Ensures connections are properly closed even if errors occur.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Access columns by name
    try:
        yield conn
    finally:
        conn.close()


@app.get("/")
def root():
    """Health check endpoint."""
    return {"status": "healthy", "service": "well-data-api"}


@app.get("/api/wells/{api_id}", response_model=WellData)
def get_well(api_id: str):
    """
    Retrieve well data by API ID.

    Args:
        api_id: The well's API identifier (e.g., "30-015-25325")

    Returns:
        WellData: Complete well information

    Raises:
        HTTPException 404: If well with given API ID not found
        HTTPException 500: If database error occurs
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Query for specific well by API ID (primary key)
            query = """
                SELECT api, operator, status, well_type, work_type,
                       directional_status, multi_lateral, mineral_owner,
                       surface_owner, surface_location, gl_elevation,
                       kb_elevation, df_elevation, single_multiple_completion,
                       potash_waiver, spud_date, last_inspection,
                       true_vertical_depth, latitude, longitude,
                       coordinate_reference_system, created_at
                FROM wells
                WHERE api = ?
            """

            cursor.execute(query, (api_id,))
            row = cursor.fetchone()

            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Well with API ID '{api_id}' not found"
                )

            # Convert database row to WellData model
            well_data = WellData.from_db_row(tuple(row))
            return well_data

    except HTTPException:
        # Re-raise HTTP exceptions (404, etc.)
        raise
    except Exception as e:
        # Catch database errors, connection issues, etc.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )


@app.get("/api/wells", response_model=list[WellData])
def list_wells(limit: int = 25, offset: int = 0):
    """
    List all wells with optional pagination.

    Args:
        limit: Maximum number of wells to return (default: 25)
        offset: Number of wells to skip (default: 0)

    Returns:
        List[WellData]: List of well data

    Raises:
        HTTPException 500: If database error occurs
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            query = """
                SELECT api, operator, status, well_type, work_type,
                       directional_status, multi_lateral, mineral_owner,
                       surface_owner, surface_location, gl_elevation,
                       kb_elevation, df_elevation, single_multiple_completion,
                       potash_waiver, spud_date, last_inspection,
                       true_vertical_depth, latitude, longitude,
                       coordinate_reference_system, created_at
                FROM wells
                LIMIT ? OFFSET ?
            """

            cursor.execute(query, (limit, offset))
            rows = cursor.fetchall()

            # Convert all rows to WellData models
            wells = [WellData.from_db_row(tuple(row)) for row in rows]
            return wells

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database error: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    # Run with: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
    uvicorn.run(app, host="0.0.0.0", port=8000)
