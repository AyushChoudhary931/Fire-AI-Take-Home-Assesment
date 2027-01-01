from enum import Enum

from pydantic import BaseModel


class CorruptionType(str, Enum):
    RENAMED_COLUMN = "renamed_column"
    DROPPED_COLUMN = "dropped_column"
    TYPE_CHANGE = "type_change"
    DATE_FORMAT_SWITCH = "date_format_switch"
    LAT_LONG_SWAP = "lat_long_swap"
    EXACT_DUPLICATE = "exact_duplicate"
    NEAR_DUPLICATE = "near_duplicate"
    AGENCY_NULL_SPIKE = "agency_null_spike"
    CLOSED_BEFORE_CREATED = "closed_before_created"
    ZIP_BOROUGH_MISMATCH = "zip_borough_mismatch"
    COMPLAINT_DESCRIPTOR_MISMATCH = "complaint_descriptor_mismatch"
    STATUS_RESOLUTION_CONTRADICTION = "status_resolution_contradiction"
    PII_IN_FREE_TEXT = "pii_in_free_text"


class GroundTruthRecord(BaseModel):
    injection_id: str
    corruption_type: CorruptionType
    unique_key: str | None = None
    affected_columns: list[str]
    original_values: dict[str, str | None]
    corrupted_values: dict[str, str | None]
    description: str