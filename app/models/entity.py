"""Pydantic schemas for extracted entities, corrections and extraction tasks."""

from pydantic import AliasChoices, BaseModel, Field, model_validator

ENTITY_TYPES: tuple[str, ...] = ("PER", "ORG", "LOC", "MISC")
MODEL_NAME: str = "dslim/bert-base-NER"


class ExtractedEntity(BaseModel):
    """An entity extracted from a document by the NER model."""

    id: int | None = Field(None, description="Database entity id")
    document_id: int
    tenant_id: str
    matched_text: str
    entity_type: str = Field(..., pattern="^(PER|ORG|LOC|MISC)$")
    confidence: float
    start_position: int
    end_position: int
    model_name: str
    extraction_timestamp: str | None = None


class EntityCorrection(BaseModel):
    """A user correction on an extracted entity."""

    id: int | None = Field(None, description="Database correction id")
    entity_id: int
    tenant_id: str
    original_value: str
    corrected_value: str | None = None
    correction_type: str = Field(..., pattern="^(correct|wrong|corrected)$")
    user_id: int
    created_at: str | None = None


class CorrectionInput(BaseModel):
    """Schema for creating a correction.

    ``action`` is the primary field; ``correction_type`` is accepted as an
    alias for clients that use the database column name. Only the
    ``corrected`` action carries a replacement value.
    """

    action: str = Field(
        ...,
        validation_alias=AliasChoices("action", "correction_type"),
        pattern="^(correct|wrong|corrected)$",
    )
    corrected_value: str | None = None

    @model_validator(mode="after")
    def validate_corrected_value(self) -> "CorrectionInput":
        """Require a value only for 'corrected' and forbid it otherwise."""
        if self.action == "corrected":
            if self.corrected_value is None or not self.corrected_value.strip():
                raise ValueError("corrected_value is required for action 'corrected'")
        elif self.corrected_value is not None:
            raise ValueError("corrected_value is only allowed for action 'corrected'")
        return self


class ExtractionTask(BaseModel):
    """Payload dispatched from the upload handler to the extraction worker."""

    document_id: int
    tenant_id: str = Field(..., min_length=1)
    model_name: str = MODEL_NAME
