from statsmodels.tsa.api import VAR

import plotly.graph_objects as go


import requests
import pandas as pd
import numpy as np
import logging
import plotly.graph_objects as go
import pandas as pd
import numpy as np
from datetime import datetime
import plotly.graph_objects as go
import pandas as pd
import numpy as np


def create_plotly_forecast_plot(history_df: pd.DataFrame, forecast: np.array, steps: int, columns: list):
    """
    Создает график, где прогноз начинается ТОЧНО в точке окончания истории.
    """
    fig = go.Figure()

    # Проверяем, является ли индекс датой
    is_datetime_index = isinstance(history_df.index, pd.DatetimeIndex)

    if is_datetime_index and not history_df.empty:
        last_date = history_df.index[-1]

        # Пытаемся определить частоту данных (год или квартал)
        if len(history_df.index) > 1:
            freq = pd.infer_freq(history_df.index)
        else:
            # Если данных мало, предполагаем год (так как WDI часто годовой)
            freq = 'Y'

            # ВАЖНО: В новых версиях pandas 'Y' заменен на 'YE' (Year End)
        if freq == 'Y':
            freq = 'YE'

        # Если частоту определить не удалось, ставим по умолчанию год
        if freq is None:
            freq = 'YE'

        # Генерируем даты для прогноза.
        # periods=steps + 1 нужен, чтобы получить точку СЛЕДУЮЩУЮ за last_date
        future_dates = pd.date_range(start=last_date, periods=steps + 1, freq=freq)[1:]

    else:
        # Если индекс не дата (просто числа), просто продолжаем счет
        last_val = history_df.index[-1] if not history_df.empty else 0
        future_dates = list(range(last_val, last_val + steps + 1))

    # 1. Рисуем историю
    for col in columns:
        fig.add_trace(
            go.Scatter(
                x=history_df.index,
                y=history_df[col],
                mode='lines+markers',
                name=f'{col} (история)'
            )
        )

    # 2. Рисуем прогноз, используя сгенерированные future_dates
    for i, col in enumerate(columns):
        fig.add_trace(
            go.Scatter(
                x=future_dates,
                y=forecast[:, i],
                mode='lines',
                name=f'{col} (прогноз)',
                line=dict(dash='dash')
            )
        )

    # 3. Оформление
    fig.update_layout(
        title=f'Прогноз VAR ({steps} шагов)',
        xaxis_title="Время",
        yaxis_title="Значение",
        legend_title="Переменные",
        hovermode="x unified",
        template="plotly_white"
    )

    return fig.to_json()


def create_plotly_plot(history_df: pd.DataFrame, columns: list):
    """
    Создает график, где прогноз начинается ТОЧНО в точке окончания истории.
    """
    fig = go.Figure()

    # Проверяем, является ли индекс датой
    is_datetime_index = isinstance(history_df.index, pd.DatetimeIndex)

    if is_datetime_index and not history_df.empty:
        last_date = history_df.index[-1]

        # Пытаемся определить частоту данных (год или квартал)
        if len(history_df.index) > 1:
            freq = pd.infer_freq(history_df.index)
        else:
            # Если данных мало, предполагаем год (так как WDI часто годовой)
            freq = 'Y'

            # ВАЖНО: В новых версиях pandas 'Y' заменен на 'YE' (Year End)
        if freq == 'Y':
            freq = 'YE'

        # Если частоту определить не удалось, ставим по умолчанию год
        if freq is None:
            freq = 'YE'

    else:
        # Если индекс не дата (просто числа), просто продолжаем счет
        last_val = history_df.index[-1] if not history_df.empty else 0

    # 1. Рисуем историю
    for col in columns:
        fig.add_trace(
            go.Scatter(
                x=history_df.index,
                y=history_df[col],
                mode='lines+markers',
                name=f'{col} (история)'
            )
        )

    # 3. Оформление
    fig.update_layout(
        title=f'Исторические данные',
        xaxis_title="Время",
        yaxis_title="Значение",
        legend_title="Переменные",
        hovermode="x unified",
        template="plotly_white"
    )

    return fig.to_json()


def load_wdi_data(countries=None, start_year=2010, end_year=2024):
    """
    Загружает макроэкономические данные напрямую из API World Bank v2.
    Возвращает чистый DataFrame с числами (float64), готовый для VAR.
    """
    if countries is None:
        countries = ['USA']

    # Словарь индикаторов: {Код_API: Название_колонки}
    indicators = {
        'NY.GDP.MKTP.KD.ZG': 'gdp_growth',
        'FP.CPI.TOTL.ZG': 'inflation',
        'SL.UEM.TOTL.ZS': 'unemployment'
    }

    # Преобразуем список стран в строку через точку с запятой (формат API WB)
    country_str = ";".join(countries)
    print(start_year)
    print(end_year)
    # Параметры запроса
    params = {
        'date': f'{start_year}:{end_year}',
        'format': 'json',
        'per_page': '1000'
    }

    all_data = []

    try:
        for api_code, col_name in indicators.items():
            url = f'http://api.worldbank.org/v2/country/{country_str}/indicator/{api_code}'

            response = requests.get(url, params=params, timeout=10)
            print(response.url)
            response.raise_for_status()

            json_data = response.json()

            # Проверка структуры ответа API
            if len(json_data) < 2 or not isinstance(json_data[1], list):
                logging.warning(f"No data found for indicator {api_code}")
                continue

            records = json_data[1]

            for record in records:
                # Проверяем, что значение существует и не является пустой строкой
                value = record.get('value')
                if value is not None and value != "":
                    all_data.append({
                        'country': record['country']['id'],
                        'year': int(record['date']),  # Год как целое число
                        'indicator_code': api_code,
                        'value': value
                    })

        if not all_data:
            logging.error("API World Bank returned empty data for all indicators.")
            return pd.DataFrame()

        # Преобразуем в "длинный" DataFrame
        df_raw = pd.DataFrame(all_data)

        # Используем Pivot, чтобы превратить строки индикаторов в колонки
        df_pivot = df_raw.pivot_table(
            index=['country', 'year'],
            columns='indicator_code',
            values='value'
        ).reset_index()

        # Переименовываем колонки в читаемый вид
        rename_map = {code: name for code, name in indicators.items()}
        df_pivot.rename(columns=rename_map, inplace=True)
        df_pivot.columns.name = None

        # === ГЛАВНОЕ ИСПРАВЛЕНИЕ ОШИБКИ 'dtype object' ===

        # 1. Принудительно приводим все значения к числовому типу.
        #    Если в ячейке была строка '2.5' или 'N/A', это сделает из них float или NaN.
        for col in df_pivot.columns:
            if col not in ['country', 'year']:  # Не трогаем служебные колонки
                df_pivot[col] = pd.to_numeric(df_pivot[col], errors='coerce')

        # 2. Удаляем строки, где есть любые пропуски (NaN).
        #    Это критически важно для VAR, так как он не умеет работать с пропусками.
        df_pivot = df_pivot.dropna()

        # Если после удаления пропусков данных не осталось
        if df_pivot.empty:
            logging.error("All data was dropped due to NaN values after conversion.")
            return pd.DataFrame()

        # Сортируем по годам для корректной работы временных рядов
        df_pivot.sort_values(by=['country', 'year'], inplace=True)

        # Устанавливаем год как индекс (удобно для VAR)
        df_pivot.set_index('year', inplace=True)

        # В функции load_wdi_data (перед return)

        # Выбираем ТОЛЬКО числовые колонки для модели
        numeric_cols = [col for col in df_pivot.columns if col not in ['country', 'year']]
        final_data = df_pivot[numeric_cols]

        # Сбрасываем индекс года, чтобы он стал колонкой (или оставляем, но тогда в run_var_analysis нужен reset_index)
        # Вариант А: Оставить год индексом (если в run_var_analysis есть reset_index)
        final_data.index.name = 'Year'

        # Вариант Б: Сделать год обычной колонкой (более надежно)
        # final_data = final_data.reset_index()

        logging.info(f"Успешно загружено {len(final_data)} строк. Типы данных: {final_data.dtypes.to_dict()}")
        return final_data

        logging.info(f"Успешно загружено {len(df_pivot)} строк ЧИСТЫХ числовых данных из WDI.")
        return df_pivot

    except Exception as e:
        logging.error(f"Ошибка при запросе к API WDI: {e}")
        return pd.DataFrame()


def run_var_analysis(full_data: pd.DataFrame, start_year, end_year, steps: int = 5):
    """
    Обучает модель VAR на данных Всемирного банка.
    Так как данные годовые, 'steps' будет означать количество лет прогноза.
    """
    print(full_data)
    data = full_data.loc[start_year:end_year].copy()
    print(data)
    if data.empty:
        return {"error": "Dataframe is empty"}

    # Для VAR ряды должны быть стационарными.
    # GDP Growth и Inflation обычно стационарны, Unemployment тоже.
    # Проверим на всякий случай (или просто будем брать разности, если нужно)

    model_data = data[['gdp_growth', 'inflation', 'unemployment']]

    # Проверка размерности (нужно минимум (lags + 1) строк)
    if len(model_data) < 4:
        return {"error": "Not enough data points for VAR model after dropping NA"}

    try:
        model = VAR(data)
        results = model.select_order()
        chosen_lag = results.aic if results.aic else 1

        # === ГАРАНТИРОВАННОЕ ИСПРАВЛЕНИЕ ОШИБКИ ===

        # 1. Сбрасываем индекс (если там 'year'), чтобы он не мешал
        data_numeric = data.reset_index(drop=True)

        # 2. Применяем pd.to_numeric ко ВСЕМ колонкам сразу.
        #    errors='coerce' превратит любой мусор в NaN.
        data_numeric = data_numeric.apply(pd.to_numeric, errors='coerce')

        # 3. Удаляем строки с пропусками, которые могли возникнуть на шаге 2
        data_numeric = data_numeric.dropna()

        # 4. Проверка: если остались не-числовые типы (на всякий случай)
        data_numeric = data_numeric.select_dtypes(include=[np.number])

        # 5. Теперь передаем в fit гарантированно чистый DataFrame
        var_result = model.fit(chosen_lag)

        forecast = var_result.forecast(data.values[-chosen_lag:], steps=steps)

        # Создаем DataFrame для истории (для красивого отображения на графике)
        history_df = data.copy()
        to_add = np.array(history_df.tail(1).values.flatten().tolist())
        forecast = np.concatenate(([to_add], forecast))

        result = {
            "lag": int(chosen_lag),
            "summary": str(var_result.summary()),
            "forecast": forecast.tolist(),
            "columns": data.columns.tolist(),
            "years": data.index.tolist(),
            "plot_json": create_plotly_forecast_plot(history_df, forecast, steps, data.columns.tolist()),
            "plot_json_full": create_plotly_plot(full_data, full_data.columns.tolist())
        }

        return result
    except Exception as e:
        return {"error": str(e)}
