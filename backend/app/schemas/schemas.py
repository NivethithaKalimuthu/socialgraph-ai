from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Register(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)
    password: str = Field(min_length=10, max_length=200)
    name: str = Field(min_length=1, max_length=80)


class Login(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(max_length=200)


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


class AlertUpdate(BaseModel):
    status: Literal["open", "investigating", "dismissed", "resolved"]


class Weights(BaseModel):
    behaviour: float = Field(ge=0, le=1)
    content: float = Field(ge=0, le=1)
    graph: float = Field(ge=0, le=1)
    coordination: float = Field(ge=0, le=1)


class Levels(BaseModel):
    critical: float = Field(gt=0, le=1)
    high: float = Field(gt=0, le=1)
    medium: float = Field(gt=0, le=1)


class RiskSettings(BaseModel):
    weights: Weights
    levels: Levels
    anomaly_blend: float = Field(ge=0, le=1)

    @model_validator(mode="after")
    def consistent(self):
        if not self.levels.critical > self.levels.high > self.levels.medium:
            raise ValueError("thresholds must satisfy critical > high > medium")
        if sum(self.weights.model_dump().values()) <= 0:
            raise ValueError("at least one weight must be positive")
        return self


class AccountIn(BaseModel):
    model_config = ConfigDict(extra="allow", coerce_numbers_to_str=True)
    id: str = Field(min_length=1, max_length=100)


class PostIn(BaseModel):
    model_config = ConfigDict(extra="allow", coerce_numbers_to_str=True)
    account_id: str
    text: str = Field(max_length=10000)


class InteractionIn(BaseModel):
    model_config = ConfigDict(extra="allow", coerce_numbers_to_str=True)
    source: str
    target: str


class Bundle(BaseModel):
    model_config = ConfigDict(extra="allow")
    accounts: list[AccountIn] = Field(min_length=1)
    posts: list[PostIn] = []
    interactions: list[InteractionIn] = []
