# utils/forecasting.py
import pandas as pd
import numpy as np
from pmdarima import auto_arima

def _safe_auto_arima(series, seasonal_hint=True):
    """
    Try seasonal ARIMA first (if enough data), then gracefully fall back to
    non-seasonal ARIMA, and finally to a naive/linear forecast if needed.
    """
    n = series.shape[0]
    seasonal_ok = seasonal_hint and n >= 24  # need some history for seasonality
    try:
        model = auto_arima(
            series,
            seasonal=seasonal_ok,
            m=12 if seasonal_ok else 1,
            suppress_warnings=True,
            error_action="ignore",
            stepwise=True,
            max_p=3, max_q=3, max_P=1, max_Q=1,
            d=None, D=None,  # let auto_arima infer
        )
        return model
    except Exception:
        # fall back to non-seasonal
        try:
            model = auto_arima(
                series,
                seasonal=False,
                m=1,
                suppress_warnings=True,
                error_action="ignore",
                stepwise=True,
                max_p=3, max_q=3,
                d=None,
            )
            return model
        except Exception:
            return None

def _naive_forecast(series, periods):
    """Simple fallback: last value or linear trend if possible."""
    if len(series) == 0:
        return [0.0] * periods
    if len(series) == 1:
        return [float(series.iloc[-1])] * periods

    # linear trend fallback on the last min(24, n) points
    y = series.dropna().astype(float)
    y = y.iloc[-min(24, len(y)):]
    x = np.arange(len(y))
    try:
        coeffs = np.polyfit(x, y.values, 1)  # y = a*x + b
        a, b = coeffs[0], coeffs[1]
        future_x = np.arange(len(y), len(y) + periods)
        yhat = a * future_x + b
        return [float(v) for v in yhat]
    except Exception:
        return [float(y.iloc[-1])] * periods

def forecast_series(date_sales, periods=6, freq="MS"):
    """
    date_sales: list of (date_str, value) e.g. [("2024-01-01", 123.4), ...]
    Returns: list of (YYYY-MM-01, float) for the forecast horizon.
    """
    if not date_sales:
        return []

    # Build monthly series (sum per month), fill gaps with 0 instead of ffill (safer for ARIMA)
    df = pd.DataFrame(date_sales, columns=["ds", "y"])
    df["ds"] = pd.to_datetime(df["ds"])
    df["y"] = pd.to_numeric(df["y"], errors="coerce").fillna(0.0)
    df = df.sort_values("ds")
    monthly = (
        df.set_index("ds")["y"]
          .asfreq(freq)
          .fillna(0.0)  # missing months => 0 sales
    )

    # Ensure non-negative floats
    monthly = monthly.astype(float)
    monthly = monthly.replace([np.inf, -np.inf], np.nan).fillna(0.0)

    model = _safe_auto_arima(monthly, seasonal_hint=True)

    if model is not None:
        try:
            fc = model.predict(n_periods=periods)
            fc = [float(v) for v in fc]
        except Exception:
            fc = _naive_forecast(monthly, periods)
    else:
        fc = _naive_forecast(monthly, periods)

    # Build future monthly index
    last = monthly.index[-1]
    future_idx = pd.date_range(last + pd.tseries.offsets.DateOffset(months=1),
                               periods=periods, freq=freq)
    out = [(d.strftime("%Y-%m-01"), float(v)) for d, v in zip(future_idx, fc)]
    return out
