from pydantic import BaseModel, Field, AliasChoices, model_validator
from typing import Optional, Dict, Any
from datetime import datetime


class WellData(BaseModel):
    """Pydantic model for well data scraped from the website."""

    api: str = Field(..., alias="API", description="API number - primary identifier for the well")
    operator: Optional[str] = Field(None, alias="Operator")
    status: Optional[str] = Field(None, alias="Status")
    well_type: Optional[str] = Field(None, alias="Well Type")
    work_type: Optional[str] = Field(None, alias="Work Type")
    directional_status: Optional[str] = Field(None, validation_alias=AliasChoices("Directional Status", "Direction"))
    multi_lateral: Optional[str] = Field(None, alias="Multi-Lateral")
    mineral_owner: Optional[str] = Field(None, alias="Mineral Owner")
    surface_owner: Optional[str] = Field(None, alias="Surface Owner")
    surface_location: Optional[str] = Field(None, alias="Surface Location")
    gl_elevation: Optional[str] = Field(None, alias="GL Elevation")
    kb_elevation: Optional[str] = Field(None, alias="KB Elevation")
    df_elevation: Optional[str] = Field(None, alias="DF Elevation")
    single_multiple_completion: Optional[str] = Field(None, validation_alias=AliasChoices("Single/Multiple Completion", "Sing/Mult Compl"))
    potash_waiver: Optional[str] = Field(None, alias="Potash Waiver")
    spud_date: Optional[str] = Field(None, validation_alias=AliasChoices("Spud Date", "Spud"))
    last_inspection: Optional[str] = Field(None, alias="Last Inspection")
    true_vertical_depth: Optional[str] = Field(None, validation_alias=AliasChoices("True Vertical Depth", "TVD"))
    latitude: Optional[str] = Field(None, alias="Latitude")
    longitude: Optional[str] = Field(None, alias="Longitude")
    lat_long_raw: Optional[str] = Field(None, validation_alias=AliasChoices("Lat/Long"), exclude=True)
    coordinate_reference_system: Optional[str] = Field(None, validation_alias=AliasChoices("Coordinate Reference System", "CRS"), serialization_alias="CRS")

    model_config = {
        "populate_by_name": True,  # Allow initialization by field name or alias
    }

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
            self.spud_date,
            self.last_inspection,
            self.true_vertical_depth,
            self.latitude,
            self.longitude,
            self.coordinate_reference_system
        )
