from pydantic import BaseModel
from typing import List, TypeVar, Generic, Optional
from pydantic.generics import GenericModel

T = TypeVar('T')


class PaginatedResponse(GenericModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool

    class Config:
        arbitrary_types_allowed = True


class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 20
    sort_by: Optional[str] = "created_at"
    sort_order: Optional[str] = "desc"

    @validator('page')
    def validate_page(cls, v):
        if v < 1:
            raise ValueError('Page must be greater than 0')
        return v

    @validator('page_size')
    def validate_page_size(cls, v):
        if v < 1 or v > 100:
            raise ValueError('Page size must be between 1 and 100')
        return v
