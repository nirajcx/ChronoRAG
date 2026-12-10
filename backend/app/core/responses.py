from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Success(BaseModel, Generic[T]):
    ok: Literal[True] = True
    data: T


class FieldIssue(BaseModel):
    field: str
    message: str


class ApiProblem(BaseModel):
    code: str
    message: str
    fields: list[FieldIssue] = Field(default_factory=list)


class Failure(BaseModel):
    ok: Literal[False] = False
    error: ApiProblem
    request_id: str


# FastAPI otherwise advertises its built-in validation body for 422.
ERROR_RESPONSES = {"default": {"model": Failure}, 422: {"model": Failure}}
