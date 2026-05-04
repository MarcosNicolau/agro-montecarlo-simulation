"""
Etapa 2: clasificación de regímenes (estable/estresado) y matriz Markov.

Funciones:
    compute_market_stress(returns, window)  -> pd.Series
    classify_regimes(returns, window, p)    -> pd.Series (0=estable, 1=estresado)
    estimate_markov_matrix(regimes)         -> np.ndarray (2x2)
    stationary_distribution(P_trans)        -> np.ndarray (2,)
    load_or_compute(returns)                -> (regimes, P_trans)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config

REGIMES_PATH = config.DATA_DIR / "regimes.parquet"
MARKOV_PATH = config.DATA_DIR / "markov_matrix.npy"

# Codificación de regímenes
ESTABLE = 0
ESTRESADO = 1
REGIME_NAMES = {ESTABLE: "estable", ESTRESADO: "estresado"}


def compute_market_stress(returns: pd.DataFrame, window: int = config.VOL_WINDOW) -> pd.Series:
    """Indicador agregado de tensión del mercado.

    Para cada activo, calcula la volatilidad rolling de `window` días, la
    estandariza (z-score) sobre la historia del activo, y promedia los
    z-scores entre activos. El resultado es una serie adimensional donde
    valores altos indican días de mercado tenso para el conjunto.
    """
    rolling_vol = returns.rolling(window=window).std()
    z_scores = (rolling_vol - rolling_vol.mean()) / rolling_vol.std()
    aggregate = z_scores.mean(axis=1)
    aggregate.name = "market_stress"
    return aggregate


def classify_regimes(
    returns: pd.DataFrame,
    window: int = config.VOL_WINDOW,
    percentile: int = config.STRESS_PERCENTILE,
) -> pd.Series:
    """Etiqueta cada día como estable (0) o estresado (1).

    Días con indicador agregado por encima del percentil dado se marcan
    como estresados. Los primeros `window` días no tienen indicador
    definido y se descartan.
    """
    stress = compute_market_stress(returns, window=window).dropna()
    threshold = np.percentile(stress.values, percentile)
    regimes = (stress >= threshold).astype(int)
    regimes.name = "regime"
    return regimes


def estimate_markov_matrix(regimes: pd.Series) -> np.ndarray:
    """Estima la matriz de transición Markov de 2 estados desde una serie de etiquetas.

    Returns:
        Array 2x2 donde P[i][j] es la probabilidad estimada de que mañana
        el régimen sea j dado que hoy es i.
    """
    n_states = 2
    counts = np.zeros((n_states, n_states), dtype=np.int64)
    today = regimes.values[:-1]
    tomorrow = regimes.values[1:]
    for s, t in zip(today, tomorrow):
        counts[s, t] += 1

    row_sums = counts.sum(axis=1, keepdims=True)
    if (row_sums == 0).any():
        raise ValueError("Algún estado nunca aparece en la serie de regímenes.")
    P = counts / row_sums
    return P


def stationary_distribution(P_trans: np.ndarray) -> np.ndarray:
    """Distribución estacionaria de la cadena Markov.

    Resolvemos π·P = π con Σπ = 1 vía el autovector asociado al autovalor 1.
    """
    eigvals, eigvecs = np.linalg.eig(P_trans.T)
    idx = int(np.argmin(np.abs(eigvals - 1.0)))
    pi = np.real(eigvecs[:, idx])
    pi = pi / pi.sum()
    return pi


def load_or_compute(returns: pd.DataFrame, force: bool = False) -> tuple[pd.Series, np.ndarray]:
    """Pipeline completo: regímenes + matriz Markov, con caché en disco."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    if REGIMES_PATH.exists() and MARKOV_PATH.exists() and not force:
        regimes = pd.read_parquet(REGIMES_PATH)["regime"]
        P_trans = np.load(MARKOV_PATH)
        return regimes, P_trans

    regimes = classify_regimes(returns)
    P_trans = estimate_markov_matrix(regimes)

    regimes.to_frame().to_parquet(REGIMES_PATH)
    np.save(MARKOV_PATH, P_trans)

    return regimes, P_trans


if __name__ == "__main__":
    from . import data

    prices, returns = data.load_or_fetch()
    regimes, P_trans = load_or_compute(returns, force=True)

    print("=== Clasificación de regímenes ===")
    counts = regimes.value_counts().sort_index()
    proportion = (counts / counts.sum() * 100).round(1)
    print(f"  Estable:    {counts[ESTABLE]:>5} días ({proportion[ESTABLE]}%)")
    print(f"  Estresado:  {counts[ESTRESADO]:>5} días ({proportion[ESTRESADO]}%)")
    print(f"  Total:      {counts.sum():>5} días")
    print()

    print("=== Matriz de transición P_trans ===")
    df_p = pd.DataFrame(
        P_trans,
        index=["desde estable", "desde estresado"],
        columns=["a estable", "a estresado"],
    )
    print(df_p.round(4).to_string())
    print()

    print("=== Validaciones ===")
    print(f"  Filas suman 1: {np.allclose(P_trans.sum(axis=1), 1.0)}")
    pi = stationary_distribution(P_trans)
    print(f"  Distribución estacionaria: estable={pi[ESTABLE]:.3f}, estresado={pi[ESTRESADO]:.3f}")
    print(f"  Proporción observada:      estable={proportion[ESTABLE]/100:.3f}, estresado={proportion[ESTRESADO]/100:.3f}")
    print()

    print("=== Períodos estresados detectados (años con más días estresados) ===")
    by_year = regimes.groupby(regimes.index.year).sum().sort_values(ascending=False)
    print(by_year.head(7).to_string())
    print()

    print("=== Archivos guardados ===")
    print(f"  {REGIMES_PATH} ({REGIMES_PATH.stat().st_size // 1024} KB)")
    print(f"  {MARKOV_PATH} ({MARKOV_PATH.stat().st_size} bytes)")
