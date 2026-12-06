from fastapi import APIRouter
import pandas as pd
from app.schemas.var import VARForecastResponse
from app.services.var_service import load_wdi_data, run_var_analysis

router = APIRouter(prefix="/api/var", tags=["VAR Model"])


# Новый эндпоинт для работы с данными Всемирного банка
@router.get("/worldbank")
async def get_var_worldbank(
        country: str = "USA",
        start: int = 2010,
        end: int = 2024,
        steps: int = 5
):
    # 1. Загрузка данных на основе выбора пользователя
    data = load_wdi_data(countries=[country], start_year=start, end_year=2026)

    if data.empty or "error" in data:
        return {"error": "Failed to load data from World Bank for the selected parameters."}

    # 2. Обучение модели и прогноз
    result = run_var_analysis(data, start_year=start, end_year=end, steps=steps)

    # 3. Дополняем результат метаданными для отображения в UI
    if "error" not in result:
        result["country"] = country
        result["start_year"] = start
        result["end_year"] = end

    if isinstance(result.get("full_data"), pd.DataFrame):
        result["full_data"] = result["full_data"].to_dict(orient="list")

    return result


@router.get("/forecast", response_model=VARForecastResponse)
async def get_var_forecast(steps: int = 10):
    data = run_var_analysis(run_var_analysis.__globals__['load_real_data'](), steps)
    return data
