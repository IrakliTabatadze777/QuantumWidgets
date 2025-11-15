from pydantic import BaseModel, Field, validator


class WidgetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    complexity_score: int = Field(..., ge=1)

    @validator('name')
    def trim_name(cls, value: str) -> str:
        return value.strip()


class WidgetResponse(BaseModel):
    widget_id: int = Field(..., alias='widget_id')
    status: str

    class Config:
        orm_mode = True
        allow_population_by_field_name = True

