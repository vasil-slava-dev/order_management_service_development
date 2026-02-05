from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ProductCategory(str, Enum):
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    BOOKS = "books"
    FOOD = "food"
    OTHER = "other"


class ProductBase(BaseModel):
    sku: str = Field(..., min_length=3, max_length=100)
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    price: float = Field(..., gt=0)
    discount_price: Optional[float] = Field(None, gt=0)
    stock_quantity: int = Field(0, ge=0)
    category: Optional[ProductCategory] = None
    image_url: Optional[str] = None


class ProductCreate(ProductBase):
    @validator('discount_price')
    def validate_discount_price(cls, v, values):
        if v and 'price' in values and v >= values['price']:
            raise ValueError('Discount price must be less than regular price')
        return v


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    price: Optional[float] = Field(None, gt=0)
    discount_price: Optional[float] = Field(None, gt=0)
    stock_quantity: Optional[int] = Field(None, ge=0)
    category: Optional[ProductCategory] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None

    @validator('discount_price')
    def validate_discount_price(cls, v, values):
        if v and 'price' in values and values['price'] and v >= values['price']:
            raise ValueError('Discount price must be less than regular price')
        return v


class ProductResponse(ProductBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ProductInventoryUpdate(BaseModel):
    quantity_change: int
    action: str = Field(..., regex="^(sale|restock|adjustment)$")
    reason: Optional[str] = None


class ProductSearchParams(BaseModel):
    search: Optional[str] = None
    category: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    in_stock: Optional[bool] = None
    page: int = 1
    page_size: int = 20
    sort_by: str = "created_at"
    sort_order: str = "desc"
