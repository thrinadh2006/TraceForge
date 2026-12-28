from pydantic import BaseModel


class HealthResponse(BaseModel):
    name: str
    status: str
    version: str