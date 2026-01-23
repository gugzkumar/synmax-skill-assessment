from pydantic import BaseModel, Field, AliasChoices, model_validator, field_validator
from typing import Optional, Dict, Any, List
from datetime import datetime, date


class WellData(BaseModel):
    """Pydantic model for well data scraped from the website."""

    api: str = Field(..., alias="API", description="API number - primary identifier for the well")
    operator: Optional[str] = Field(None, alias="Operator")
    status: Optional[str] = Field(None, alias="Status")
    well_type: Optional[str] = Field(None, alias="Well Type")
    work_type: Optional[str] = Field(None, alias="Work Type")
    directional_status: Optional[str] = Field(None, validation_alias=AliasChoices("Directional Status", "Direction"), serialization_alias="Directional Status")
    multi_lateral: Optional[str] = Field(None, alias="Multi-Lateral")
    mineral_owner: Optional[str] = Field(None, alias="Mineral Owner")
    surface_owner: Optional[str] = Field(None, alias="Surface Owner")
    surface_location: Optional[str] = Field(None, alias="Surface Location")
    gl_elevation: Optional[float] = Field(None, alias="GL Elevation")
    kb_elevation: Optional[float] = Field(None, alias="KB Elevation")
    df_elevation: Optional[float] = Field(None, alias="DF Elevation")
    single_multiple_completion: Optional[str] = Field(None, validation_alias=AliasChoices("Single/Multiple Completion", "Sing/Mult Compl"), serialization_alias='Single/Multiple Completion')
    potash_waiver: Optional[str] = Field(None, alias="Potash Waiver")
    spud_date: Optional[date] = Field(None, validation_alias=AliasChoices("Spud Date", "Spud"), serialization_alias="Spud Date")
    last_inspection: Optional[date] = Field(None, alias="Last Inspection")
    true_vertical_depth: Optional[float] = Field(None, validation_alias=AliasChoices("True Vertical Depth", "TVD"), serialization_alias="TVD")
    latitude: Optional[float] = Field(None, alias="Latitude")
    longitude: Optional[float] = Field(None, alias="Longitude")
    lat_long_raw: Optional[str] = Field(None, validation_alias=AliasChoices("Lat/Long"), exclude=True)
    coordinate_reference_system: Optional[str] = Field(None, validation_alias=AliasChoices("Coordinate Reference System", "CRS"), serialization_alias="CRS")

    model_config = {
        "populate_by_name": True,  # Allow initialization by field name or alias
    }

    @field_validator('gl_elevation', 'kb_elevation', 'df_elevation', 'true_vertical_depth', 'latitude', 'longitude', mode='before')
    @classmethod
    def parse_float_fields(cls, v):
        """Convert string values to float, handling empty strings and None."""
        if v is None or v == '' or (isinstance(v, str) and v.strip() == ''):
            return None
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            try:
                return float(v.strip())
            except ValueError:
                return None
        return None

    @field_validator('spud_date', 'last_inspection', mode='before')
    @classmethod
    def parse_date_fields(cls, v):
        """Convert string values to date, handling various date formats."""
        if v is None or v == '' or (isinstance(v, str) and v.strip() == ''):
            return None
        if isinstance(v, date):
            return v
        if isinstance(v, datetime):
            return v.date()
        if isinstance(v, str):
            v = v.strip()
            # Try common date formats
            for fmt in ['%Y-%m-%d', '%m/%d/%Y', '%m-%d-%Y', '%d/%m/%Y', '%Y/%m/%d']:
                try:
                    return datetime.strptime(v, fmt).date()
                except ValueError:
                    continue
        return None

    @model_validator(mode='before')
    @classmethod
    def parse_lat_long(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse latitude, longitude, and CRS from the Lat/Long field if present.
        Example format: "32.8157602576382,-104.131764955073 NAD83"
        """
        # Get the raw lat/long value using either alias
        latlong_raw = data.get("Lat/Long") or data.get("lat_long_raw")

        # Only parse if we have a value and lat/lon aren't already set
        if latlong_raw and not data.get("Latitude") and not data.get("Longitude"):
            parts = latlong_raw.split()

            if parts:
                first_part = parts[0]

                # Parse lat/long from first part (format: "lat,lon")
                if "," in first_part:
                    lat, lon = first_part.split(",", 1)
                    data["Latitude"] = lat.strip() or None
                    data["Longitude"] = lon.strip() or None

                # Extract CRS from remaining parts if present (e.g., "NAD83")
                if len(parts) > 1 and not data.get("Coordinate Reference System") and not data.get("CRS"):
                    crs = " ".join(parts[1:]).strip()
                    data["Coordinate Reference System"] = crs or None

        return data

    def to_db_tuple(self) -> tuple:
        """Convert the model to a tuple for database insertion."""
        return (
            self.api,
            self.operator,
            self.status,
            self.well_type,
            self.work_type,
            self.directional_status,
            self.multi_lateral,
            self.mineral_owner,
            self.surface_owner,
            self.surface_location,
            self.gl_elevation,
            self.kb_elevation,
            self.df_elevation,
            self.single_multiple_completion,
            self.potash_waiver,
            self.spud_date.isoformat() if self.spud_date else None,
            self.last_inspection.isoformat() if self.last_inspection else None,
            self.true_vertical_depth,
            self.latitude,
            self.longitude,
            self.coordinate_reference_system
        )

    @classmethod
    def from_db_row(cls, row: tuple) -> "WellData":
        """
        Create a WellData instance from a database row tuple.

        Args:
            row: Tuple with fields in database column order:
                 (api, operator, status, well_type, work_type, directional_status,
                  multi_lateral, mineral_owner, surface_owner, surface_location,
                  gl_elevation, kb_elevation, df_elevation, single_multiple_completion,
                  potash_waiver, spud_date, last_inspection, true_vertical_depth,
                  latitude, longitude, coordinate_reference_system, created_at)

        Returns:
            WellData instance with populated_by_name=True allowing field name usage
        """
        # Helper to parse date strings from database
        def parse_date_str(date_str):
            if date_str is None or date_str == '':
                return None
            if isinstance(date_str, date):
                return date_str
            try:
                return datetime.fromisoformat(date_str).date()
            except (ValueError, AttributeError):
                return None

        return cls(
            api=row[0],
            operator=row[1],
            status=row[2],
            well_type=row[3],
            work_type=row[4],
            directional_status=row[5],
            multi_lateral=row[6],
            mineral_owner=row[7],
            surface_owner=row[8],
            surface_location=row[9],
            gl_elevation=row[10],
            kb_elevation=row[11],
            df_elevation=row[12],
            single_multiple_completion=row[13],
            potash_waiver=row[14],
            spud_date=parse_date_str(row[15]),
            last_inspection=parse_date_str(row[16]),
            true_vertical_depth=row[17],
            latitude=row[18],
            longitude=row[19],
            coordinate_reference_system=row[20]
            # Note: row[21] is created_at (not part of WellData model)
        )


class GeoLocation(BaseModel):
    """Represents a geographic location as a longitude-latitude pair."""

    longitude: float = Field(..., description="Longitude coordinate")
    latitude: float = Field(..., description="Latitude coordinate")


class GeoLine(BaseModel):
    """Represents a geographic line defined by two GeoLocation points."""

    start: GeoLocation = Field(..., description="Starting point of the line")
    end: GeoLocation = Field(..., description="Ending point of the line")


class GeoPolygon(BaseModel):
    """Represents a geographic polygon defined by an ordered list of GeoLocation points."""

    points: List[GeoLocation] = Field(..., description="Ordered list of points defining the polygon boundary")

    def construct_sql_filters(self, lon_col: str = "longitude", lat_col: str = "latitude") -> tuple[str, dict]:
        """
        Construct SQL WHERE clause to filter points inside the polygon using ray casting algorithm.

        Args:
            lon_col: Name of the longitude column in the database
            lat_col: Name of the latitude column in the database

        Returns:
            Tuple of (sql_condition, parameters_dict) where:
            - sql_condition: SQL WHERE clause condition as a string
            - parameters_dict: Dictionary of named parameters to bind

        Example:
            polygon = GeoPolygon(points=[...])
            condition, params = polygon.construct_sql_filters()
            # Use in query: f"SELECT * FROM wells WHERE {condition}", params
        """
        if len(self.points) < 3:
            raise ValueError("Polygon must have at least 3 points")

        # Build ray-casting algorithm in SQL
        # For each edge of the polygon, check if a ray from the test point crosses it
        conditions = []
        params = {}

        for i in range(len(self.points)):
            p1 = self.points[i]
            p2 = self.points[(i + 1) % len(self.points)]  # Wrap around to close the polygon

            # Store polygon points as parameters
            params[f"poly_lat_{i}"] = p1.latitude
            params[f"poly_lon_{i}"] = p1.longitude
            params[f"poly_lat_{i}_next"] = p2.latitude
            params[f"poly_lon_{i}_next"] = p2.longitude

            # Ray casting condition for this edge
            # Check if horizontal ray from point intersects with edge
            edge_condition = f"""(
                ((:poly_lat_{i} > {lat_col}) != (:poly_lat_{i}_next > {lat_col}))
                AND
                ({lon_col} < (:poly_lon_{i} + (:poly_lon_{i}_next - :poly_lon_{i}) *
                    ({lat_col} - :poly_lat_{i}) / (:poly_lat_{i}_next - :poly_lat_{i})))
            )"""
            conditions.append(edge_condition)

        # Join all edge conditions - count crossings using CASE statements
        # Point is inside if number of crossings is odd
        crossings_sum = " + ".join([
            f"CASE WHEN {cond} THEN 1 ELSE 0 END"
            for cond in conditions
        ])

        sql_condition = f"(({crossings_sum}) % 2 = 1)"

        return sql_condition, params
