from pydantic import BaseModel
from typing import List, Optional

class GSInput(BaseModel):
    vectors: List[List[float]] # Список векторов (каждый вектор - список координат)

class GSOutput(BaseModel):
    q_matrix: List[List[float]]
    message: Optional[str] = None