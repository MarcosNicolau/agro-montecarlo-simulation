"""
Etapa 4: matriz de covarianza Σ por régimen y descomposición de Cholesky.

La matriz Σ describe cómo varían y co-varían los retornos entre activos.
La factorización de Cholesky L tal que L·Lᵀ = Σ se usa en Motor 1 para
imprimir correlación a muestras independientes.

Funciones:
    compute_covariances(returns, regimes) -> dict[regime_name] = np.ndarray
    cholesky_decomp(sigma)                -> np.ndarray (lower triangular)
    correlation_from_covariance(sigma)    -> np.ndarray
    load_or_compute(returns, regimes)     -> (covariances, choleskys)
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config
from .regimes import REGIME_NAMES

COVS_PATH = config.DATA_DIR / "covariances.npz"
CHOLESKYS_PATH = config.DATA_DIR / "choleskys.npz"


def compute_covariances(
    returns: pd.DataFrame, regimes: pd.Series
) -> dict[str, np.ndarray]:
    """Matriz de covarianza por régimen.

    Returns:
        Dict {regime_name: Σ} donde Σ es 5×5 (en el orden de config.TICKER_LIST).
    """
    aligned = returns.loc[regimes.index, config.TICKER_LIST]
    out: dict[str, np.ndarray] = {}
    for regime_id, regime_name in REGIME_NAMES.items():
        mask = regimes.values == regime_id
        sub = aligned.values[mask]
        sigma = np.cov(sub, rowvar=False, ddof=1)
        out[regime_name] = sigma.astype(np.float64)
    return out


def cholesky_decomp(sigma: np.ndarray) -> np.ndarray:
    """Descomposición de Cholesky: devuelve L triangular inferior con L·Lᵀ = Σ."""
    return np.linalg.cholesky(sigma)


def correlation_from_covariance(sigma: np.ndarray) -> np.ndarray:
    """Convierte una matriz de covarianza en matriz de correlación."""
    sd = np.sqrt(np.diag(sigma))
    return sigma / np.outer(sd, sd)


def load_or_compute(
    returns: pd.DataFrame,
    regimes: pd.Series,
    force: bool = False,
) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Pipeline completo Etapa 4 con caché en disco."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    if COVS_PATH.exists() and CHOLESKYS_PATH.exists() and not force:
        with np.load(COVS_PATH) as f:
            covs = {k: f[k] for k in f.files}
        with np.load(CHOLESKYS_PATH) as f:
            chols = {k: f[k] for k in f.files}
        return covs, chols

    covs = compute_covariances(returns, regimes)
    chols = {name: cholesky_decomp(sigma) for name, sigma in covs.items()}

    np.savez(COVS_PATH, **covs)
    np.savez(CHOLESKYS_PATH, **chols)
    return covs, chols


if __name__ == "__main__":
    from . import data, regimes as regimes_mod

    prices, returns = data.load_or_fetch()
    regimes, _ = regimes_mod.load_or_compute(returns)
    covs, chols = load_or_compute(returns, regimes, force=True)

    activos = [config.TICKERS[t] for t in config.TICKER_LIST]

    for regime_name in ("estable", "estresado"):
        sigma = covs[regime_name]
        L = chols[regime_name]
        corr = correlation_from_covariance(sigma)

        print(f"=== Régimen: {regime_name.upper()} ===")
        print()
        print("Matriz de covarianza Σ (×1e4):")
        df_sigma = pd.DataFrame(sigma * 1e4, index=activos, columns=activos)
        print(df_sigma.round(2).to_string())
        print()

        print("Matriz de correlación:")
        df_corr = pd.DataFrame(corr, index=activos, columns=activos)
        print(df_corr.round(2).to_string())
        print()

        print("Validaciones:")
        print(f"  Simétrica:       {np.allclose(sigma, sigma.T)}")
        eigvals = np.linalg.eigvalsh(sigma)
        print(f"  Autovalores > 0: {(eigvals > 0).all()} (mín = {eigvals.min():.2e})")
        recon = L @ L.T
        max_err = np.max(np.abs(sigma - recon))
        print(f"  L·Lᵀ ≈ Σ:        max |Σ - L·Lᵀ| = {max_err:.2e}")
        print()
        print()

    print("=== Archivos guardados ===")
    print(f"  {COVS_PATH} ({COVS_PATH.stat().st_size} bytes)")
    print(f"  {CHOLESKYS_PATH} ({CHOLESKYS_PATH.stat().st_size} bytes)")
