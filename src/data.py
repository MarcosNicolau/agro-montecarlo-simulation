"""
Etapa 1: descarga y caché de precios + retornos.

Funciones:
    download_prices(force=False) -> pd.DataFrame
    compute_returns(prices)       -> pd.DataFrame
    load_or_fetch(force=False)    -> (prices, returns)
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import yfinance as yf

from . import config

warnings.filterwarnings("ignore", category=FutureWarning)

PRICES_PATH = config.DATA_DIR / "prices.parquet"
RETURNS_PATH = config.DATA_DIR / "returns.parquet"


def download_prices(force: bool = False) -> pd.DataFrame:
    """Descarga precios de cierre desde yfinance, cachea en parquet.

    Si el archivo cacheado existe y `force` es False, lo carga del disco.
    """
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    if PRICES_PATH.exists() and not force:
        return pd.read_parquet(PRICES_PATH)

    raw = yf.download(
        config.TICKER_LIST,
        start=config.START_DATE,
        end=config.END_DATE,
        progress=False,
        auto_adjust=False,
    )["Close"]

    # yfinance puede traer columnas con nan si algun activo no tiene datos en ciertas fechas.
    # Tiramos las filas incompletas para tener una serie alineada.
    prices = raw[config.TICKER_LIST].dropna(how="any")

    prices.index.name = "date"
    prices.to_parquet(PRICES_PATH)
    return prices


def compute_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Retornos log diarios, cacheado en parquet."""
    if RETURNS_PATH.exists():
        return pd.read_parquet(RETURNS_PATH)

    returns = np.log(prices / prices.shift(1)).dropna()
    returns.to_parquet(RETURNS_PATH)
    return returns


def load_or_fetch(force: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pipeline completo de Etapa 1: precios + retornos, listos para usar."""
    prices = download_prices(force=force)
    if force and RETURNS_PATH.exists():
        RETURNS_PATH.unlink()
    returns = compute_returns(prices)
    return prices, returns


if __name__ == "__main__":
    # Validación rápida
    prices, returns = load_or_fetch()

    print("=== Precios ===")
    print(f"  Shape: {prices.shape}")
    print(f"  Rango: {prices.index[0].date()} a {prices.index[-1].date()}")
    print(f"  NaN total: {prices.isna().sum().sum()}")
    print()

    print("=== Retornos ===")
    print(f"  Shape: {returns.shape}")
    print(f"  Rango: {returns.index[0].date()} a {returns.index[-1].date()}")
    print(f"  NaN total: {returns.isna().sum().sum()}")
    print()

    print("=== Estadística descriptiva (retornos diarios %) ===")
    desc = returns.describe().T * 100
    desc.index = [config.TICKERS[t] for t in desc.index]
    print(desc[["mean", "std", "min", "max"]].round(3).to_string())
    print()

    print("=== Archivos guardados ===")
    print(f"  {PRICES_PATH} ({PRICES_PATH.stat().st_size // 1024} KB)")
    print(f"  {RETURNS_PATH} ({RETURNS_PATH.stat().st_size // 1024} KB)")
