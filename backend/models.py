"""Request schemas. See API_CONTRACT.md."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class _Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)


class DiagnoseRequest(_Request):
    log: str = Field(min_length=1, max_length=20000)
    service: str | None = Field(default=None, max_length=100)
    use_memory: bool = True


class PreflightRequest(_Request):
    change_description: str = Field(min_length=1, max_length=4000)


class OutcomeRequest(_Request):
    diagnosis_id: str
    worked: bool
    actual_fix: str | None = Field(default=None, max_length=2000)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("actual_fix", "notes")
    @classmethod
    def blank_is_none(cls, value: str | None) -> str | None:
        return value or None
