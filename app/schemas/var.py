from pydantic import BaseModel
from typing import List, Optional

class VARForecastResponse(BaseModel):
    lag: int
    summary: str
    forecast: List[List[float]]
    columns: List[str]