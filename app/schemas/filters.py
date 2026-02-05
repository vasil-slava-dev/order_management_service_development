from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime


class OrderFilter(BaseModel):
    status: Optional[List[str]] = None
    user_id: Optional[int] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    search: Optional[str] = None

    @validator('date_to')
    def validate_dates(cls, v, values):
        if 'date_from' in values and values['date_from'] and v:
            if v < values['date_from']:
                raise ValueError('date_to must be after date_from')
        return v


class DateRangeFilter(BaseModel):
    start_date: date
    end_date: date

    @validator('end_date')
    def validate_end_date(cls, v, values):
        if 'start_date' in values and v < values['start_date']:
            raise ValueError('end_date must be after start_date')
        return v
