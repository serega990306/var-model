from fastapi import APIRouter, HTTPException
from app.services.gs_service import gram_schmidt
from app.schemas.linear import GSInput, GSOutput
import numpy as np

router = APIRouter(prefix="/api/linear", tags=["Linear Algebra"])


@router.post("/gram-schmidt", response_model=GSOutput)
async def process_gram_schmidt(input_data: GSInput):
    try:
        # Преобразуем список списков в numpy массив
        arr = np.array(input_data.vectors, dtype=float)

        # Gram-Schmidt ожидает векторы столбцами, если пользователь ввел их строками — транспонируем
        if arr.shape[0] < arr.shape[1]:
            arr = arr.T

        q_matrix = gram_schmidt(arr)

        return GSOutput(q_matrix=q_matrix.tolist())
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))