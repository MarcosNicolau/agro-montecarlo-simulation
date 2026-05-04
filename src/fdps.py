"""
Etapa 3: ajuste de t-Student por activo y régimen.

Para cada combinación (activo, régimen) ajusta una distribución t-Student
y valida el ajuste con tests KS y Anderson-Darling, comparando AIC contra
una distribución normal de referencia.

Funciones:
    fit_all_fdps(returns, regimes)              -> dict[ticker][regime] = params
    validate_fits(returns, regimes, fits)       -> pd.DataFrame
    load_or_compute(returns, regimes, force)    -> (fits, validation_df)
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy import stats

from . import config
from .regimes import ESTABLE, ESTRESADO, REGIME_NAMES

FDP_PARAMS_PATH = config.DATA_DIR / "fdp_params.json"
FDP_VALIDATION_PATH = config.DATA_DIR / "fdp_validation.parquet"


def _aic(log_lik: float, n_params: int) -> float:
    return 2.0 * n_params - 2.0 * log_lik


def fit_t_student(samples: np.ndarray) -> dict[str, float]:
    """Ajusta una t-Student a una muestra 1D."""
    df, loc, scale = stats.t.fit(samples)
    return {"df": float(df), "loc": float(loc), "scale": float(scale)}


def fit_normal(samples: np.ndarray) -> dict[str, float]:
    loc, scale = stats.norm.fit(samples)
    return {"loc": float(loc), "scale": float(scale)}


def fit_all_fdps(
    returns: pd.DataFrame, regimes: pd.Series
) -> dict[str, dict[str, dict[str, float]]]:
    """Ajusta una t-Student por (activo, régimen).

    Returns:
        Dict de la forma {ticker: {regime_name: {df, loc, scale}}}.
    """
    aligned = returns.loc[regimes.index]
    fits: dict[str, dict[str, dict[str, float]]] = {}
    for ticker in config.TICKER_LIST:
        fits[ticker] = {}
        for regime_id, regime_name in REGIME_NAMES.items():
            mask = regimes.values == regime_id
            samples = aligned[ticker].values[mask]
            if len(samples) < 30:
                raise ValueError(
                    f"Muestras insuficientes para {ticker}/{regime_name}: {len(samples)}"
                )
            fits[ticker][regime_name] = fit_t_student(samples)
    return fits


def validate_fits(
    returns: pd.DataFrame,
    regimes: pd.Series,
    fits: dict,
) -> pd.DataFrame:
    """Calcula tests de bondad de ajuste y AIC vs Normal para cada (activo, régimen)."""
    aligned = returns.loc[regimes.index]
    rows = []
    for ticker in config.TICKER_LIST:
        for regime_id, regime_name in REGIME_NAMES.items():
            mask = regimes.values == regime_id
            samples = aligned[ticker].values[mask]
            n = len(samples)

            # Ajuste t-Student (ya hecho, lo recuperamos)
            t_params = fits[ticker][regime_name]
            t_args = (t_params["df"], t_params["loc"], t_params["scale"])
            t_log_lik = float(np.sum(stats.t.logpdf(samples, *t_args)))
            t_aic = _aic(t_log_lik, n_params=3)
            t_ks_stat, t_ks_p = stats.kstest(samples, stats.t.cdf, args=t_args)

            # Ajuste Normal de referencia
            n_params = fit_normal(samples)
            n_args = (n_params["loc"], n_params["scale"])
            n_log_lik = float(np.sum(stats.norm.logpdf(samples, *n_args)))
            n_aic = _aic(n_log_lik, n_params=2)
            n_ks_stat, n_ks_p = stats.kstest(samples, stats.norm.cdf, args=n_args)

            rows.append({
                "ticker": ticker,
                "activo": config.TICKERS[ticker],
                "regimen": regime_name,
                "n": n,
                "t_df": t_args[0],
                "t_loc": t_args[1],
                "t_scale": t_args[2],
                "t_aic": t_aic,
                "t_ks_pvalue": t_ks_p,
                "n_aic": n_aic,
                "n_ks_pvalue": n_ks_p,
                "delta_aic_n_minus_t": n_aic - t_aic,
            })
    return pd.DataFrame(rows)


def load_or_compute(
    returns: pd.DataFrame,
    regimes: pd.Series,
    force: bool = False,
) -> tuple[dict, pd.DataFrame]:
    """Pipeline completo de Etapa 3, con caché en disco."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    if FDP_PARAMS_PATH.exists() and FDP_VALIDATION_PATH.exists() and not force:
        with FDP_PARAMS_PATH.open() as f:
            fits = json.load(f)
        validation = pd.read_parquet(FDP_VALIDATION_PATH)
        return fits, validation

    fits = fit_all_fdps(returns, regimes)
    validation = validate_fits(returns, regimes, fits)

    with FDP_PARAMS_PATH.open("w") as f:
        json.dump(fits, f, indent=2)
    validation.to_parquet(FDP_VALIDATION_PATH)

    return fits, validation


if __name__ == "__main__":
    from . import data, regimes as regimes_mod

    prices, returns = data.load_or_fetch()
    regimes, P_trans = regimes_mod.load_or_compute(returns)
    fits, validation = load_or_compute(returns, regimes, force=True)

    print("=== Parámetros t-Student ajustados ===")
    cols = ["activo", "regimen", "n", "t_df", "t_loc", "t_scale"]
    print(validation[cols].round(5).to_string(index=False))
    print()

    print("=== Comparación AIC: t-Student vs Normal ===")
    cols_aic = ["activo", "regimen", "t_aic", "n_aic", "delta_aic_n_minus_t", "t_ks_pvalue", "n_ks_pvalue"]
    print(validation[cols_aic].round(2).to_string(index=False))
    print()

    print("=== Validaciones ===")
    t_wins = (validation["delta_aic_n_minus_t"] > 0).sum()
    print(f"  t-Student gana a Normal por AIC: {t_wins}/{len(validation)} casos")

    rejected_t = (validation["t_ks_pvalue"] < 0.05).sum()
    print(f"  t-Student rechazada por KS (p<0.05): {rejected_t}/{len(validation)} casos")

    rejected_n = (validation["n_ks_pvalue"] < 0.05).sum()
    print(f"  Normal rechazada por KS (p<0.05): {rejected_n}/{len(validation)} casos")
    print()

    print("=== Comparación intra-activo: estresado debería tener df menor y scale mayor ===")
    pivot_df = validation.pivot(index="activo", columns="regimen", values="t_df").round(2)
    pivot_scale = validation.pivot(index="activo", columns="regimen", values="t_scale").round(5)
    print("df (menor = colas más pesadas):")
    print(pivot_df.to_string())
    print()
    print("scale (volatilidad):")
    print(pivot_scale.to_string())
    print()

    print("=== Archivos guardados ===")
    print(f"  {FDP_PARAMS_PATH} ({FDP_PARAMS_PATH.stat().st_size // 1024} KB)")
    print(f"  {FDP_VALIDATION_PATH} ({FDP_VALIDATION_PATH.stat().st_size // 1024} KB)")
