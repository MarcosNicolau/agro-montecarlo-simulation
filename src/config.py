"""Constantes globales del TP4."""

from pathlib import Path

# Rutas
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RESULTS_DIR = ROOT_DIR / "results"

# Universo de activos: complejo agroexportador argentino
TICKERS = {
    "ZS=F": "Soja",
    "ZC=F": "Maiz",
    "ZW=F": "Trigo",
    "ZL=F": "Aceite de Soja",
    "LE=F": "Ganado",
}
TICKER_LIST = list(TICKERS.keys())

# Período de datos históricos
START_DATE = "2014-01-01"
END_DATE = "2026-05-03"

# Capital inicial (USD)
V0 = 100_000.0

# Frecuencia de rebalanceo (días bursátiles)
REBAL_FREQ = 21

# Parámetros de simulación
N_PATHS = 10_000
T_MAX_DAYS = 756  # 3 años bursátiles, horizonte máximo
SEED = 42

# Parámetros de clasificación de régimen
VOL_WINDOW = 30
STRESS_PERCENTILE = 75

# Clip de retornos diarios para evitar outliers absurdos cuando la t-Student
# tiene df < 2 (varianza infinita). 25% es generoso: el peor día histórico
# observado en el dataset es -27.3% (algodón) y +19.7% (trigo).
MAX_DAILY_RETURN = 0.25
