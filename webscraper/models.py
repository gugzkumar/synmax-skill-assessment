from pydantic import BaseModel, Field, AliasChoices
from typing import Optional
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

    model_config = {
        "populate_by_name": True,  # Allow initialization by field name or alias
    }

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
            self.longitude
        )
