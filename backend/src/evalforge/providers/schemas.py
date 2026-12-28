import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr

Provider = Literal["openai", "anthropic", "documind"]


class ProviderKeyIn(BaseModel):
    provider: Provider
    api_key: SecretStr = Field(min_length=8, max_length=500)


class ProviderKeyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: Provider
    last_four: str
    created_at: datetime
