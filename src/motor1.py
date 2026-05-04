"""
Etapa 5: Motor 1, generador de trayectorias.

Para cada uno de N_PATHS caminos y T días, genera:
    1. Régimen (estable/estresado) con cadena Markov.
    2. Retornos correlacionados con marginales t-Student via cópula gaussiana.
    3. Precios via GBM discreto: P_{t+1} = P_t · exp(r_t).

Combina los modelos ajustados en las etapas 2-4. Salida cacheada en disco.

Funciones públicas:
    simulate_regimes(P_trans, n_paths, T, rng)    -> regimes (n_paths, T)
    simulate_returns(regimes, fits, covs, rng)    -> returns (n_paths, T, 5)
    simulate_paths(...)                            -> (regimes, returns, prices)
    load_or_compute(...)                           -> idem, con caché
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from . import config
from .regimes import ESTABLE, ESTRESADO, REGIME_NAMES, stationary_distribution

TRAJECTORIES_PATH = config.DATA_DIR / "trajectories.npz"


def _correlation_choleskys(covariances: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Cholesky de la matriz de correlación (no covarianza) por régimen."""
    out: dict[str, np.ndarray] = {}
    for regime_name, sigma in covariances.items():
        sd = np.sqrt(np.diag(sigma))
        corr = sigma / np.outer(sd, sd)
        out[regime_name] = np.linalg.cholesky(corr)
    return out


def simulate_regimes(
    P_trans: np.ndarray,
    n_paths: int,
    T: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Simula regímenes para n_paths trayectorias durante T días.

    Cada path arranca con régimen sorteado de la distribución estacionaria.
    Cada día siguiente se sortea según P_trans, vectorizado en paths.

    Returns:
        Matriz int8 (n_paths × T) con valores en {ESTABLE, ESTRESADO}.
    """
    regimes = np.empty((n_paths, T), dtype=np.int8)

    pi = stationary_distribution(P_trans)
    regimes[:, 0] = rng.choice([ESTABLE, ESTRESADO], size=n_paths, p=pi)

    # Probabilidad de transitar a estresado, indexada por régimen previo
    p_to_stressed = P_trans[:, ESTRESADO]  # shape (2,)

    for t in range(1, T):
        prev = regimes[:, t - 1]
        thresholds = p_to_stressed[prev]  # shape (n_paths,)
        u = rng.uniform(size=n_paths)
        regimes[:, t] = (u < thresholds).astype(np.int8)

    return regimes


def simulate_returns(
    regimes: np.ndarray,
    fits: dict,
    covariances: dict[str, np.ndarray],
    rng: np.random.Generator,
) -> np.ndarray:
    """Genera retornos con cópula gaussiana y marginales t-Student.

    Args:
        regimes: matriz (n_paths × T) de regímenes.
        fits: parámetros t-Student por (ticker, régimen).
        covariances: matrices Σ por régimen.
        rng: generador aleatorio.

    Returns:
        Tensor float64 (n_paths × T × 5) con retornos diarios.
    """
    n_paths, T = regimes.shape
    n_assets = len(config.TICKER_LIST)

    Ls_corr = _correlation_choleskys(covariances)
    L_estable = Ls_corr["estable"]
    L_estresado = Ls_corr["estresado"]

    # Paso 1: muestrear normales independientes
    Z = rng.standard_normal(size=(n_paths, T, n_assets))

    # Paso 2: aplicar Cholesky de correlación según régimen del día
    # Vectorizamos en paths, recorremos T (ineludible porque el régimen varía día a día)
    U_normal = np.empty_like(Z)
    for t in range(T):
        regime_t = regimes[:, t]
        mask_e = regime_t == ESTABLE
        mask_s = regime_t == ESTRESADO
        if mask_e.any():
            U_normal[mask_e, t, :] = Z[mask_e, t, :] @ L_estable.T
        if mask_s.any():
            U_normal[mask_s, t, :] = Z[mask_s, t, :] @ L_estresado.T

    # Paso 3: convertir a uniformes con la CDF normal estándar
    U_uniform = stats.norm.cdf(U_normal)

    # Paso 4: aplicar la inversa de t-Student por (activo, régimen)
    # Clippeamos U para evitar problemas numéricos cerca de 0 y 1, donde
    # la inversa de t-Student con df bajo diverge a ±∞.
    eps = 1e-6
    U_uniform = np.clip(U_uniform, eps, 1.0 - eps)

    R = np.empty_like(U_uniform)
    for i, ticker in enumerate(config.TICKER_LIST):
        for regime_id, regime_name in REGIME_NAMES.items():
            params = fits[ticker][regime_name]
            df = params["df"]
            loc = params["loc"]
            scale = params["scale"]
            mask = regimes == regime_id  # (n_paths × T)
            u_subset = U_uniform[..., i][mask]
            r_subset = stats.t.ppf(u_subset, df, loc=loc, scale=scale)
            R[..., i][mask] = r_subset

    # Paso 5: clip de retornos a ±25% por día.
    # Justificación: las distribuciones t-Student con df < 2 tienen varianza
    # infinita y producen outliers absurdos en muestras grandes. Los exchanges
    # de futuros aplican circuit breakers y limit up/down con magnitudes
    # similares, por lo que el clip refleja una realidad operativa.
    R = np.clip(R, -config.MAX_DAILY_RETURN, config.MAX_DAILY_RETURN)

    return R


def simulate_prices(returns: np.ndarray, initial_prices: np.ndarray) -> np.ndarray:
    """GBM discreto vectorizado: P_t = P_0 · exp(Σ retornos)."""
    log_returns_cumsum = np.cumsum(returns, axis=1)  # (n_paths × T × n_assets)
    log_p0 = np.log(initial_prices)[None, None, :]
    prices = np.exp(log_p0 + log_returns_cumsum)
    return prices


def simulate_paths(
    initial_prices: np.ndarray,
    fits: dict,
    covariances: dict[str, np.ndarray],
    P_trans: np.ndarray,
    n_paths: int = config.N_PATHS,
    T: int = config.T_MAX_DAYS,
    seed: int = config.SEED,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pipeline completo de Motor 1.

    Returns:
        regimes (n_paths × T int8), returns (n_paths × T × 5), prices (n_paths × T × 5).
    """
    rng = np.random.default_rng(seed)
    regimes = simulate_regimes(P_trans, n_paths, T, rng)
    returns = simulate_returns(regimes, fits, covariances, rng)
    prices = simulate_prices(returns, initial_prices)
    return regimes, returns, prices


def load_or_compute(
    initial_prices: np.ndarray,
    fits: dict,
    covariances: dict[str, np.ndarray],
    P_trans: np.ndarray,
    n_paths: int = config.N_PATHS,
    T: int = config.T_MAX_DAYS,
    seed: int = config.SEED,
    force: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pipeline con caché en disco. Las trayectorias se guardan en float32 para ahorrar espacio."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)

    if TRAJECTORIES_PATH.exists() and not force:
        with np.load(TRAJECTORIES_PATH) as f:
            cached_shape = f["returns"].shape
            cached_seed = int(f["seed"])
            expected_shape = (n_paths, T, len(config.TICKER_LIST))
            if cached_shape == expected_shape and cached_seed == seed:
                regimes = f["regimes"].astype(np.int8)
                returns = f["returns"].astype(np.float64)
                prices = f["prices"].astype(np.float64)
                return regimes, returns, prices

    regimes, returns, prices = simulate_paths(
        initial_prices, fits, covariances, P_trans, n_paths, T, seed
    )

    np.savez_compressed(
        TRAJECTORIES_PATH,
        regimes=regimes.astype(np.int8),
        returns=returns.astype(np.float32),
        prices=prices.astype(np.float32),
        seed=np.array([seed]),
    )
    return regimes, returns, prices


if __name__ == "__main__":
    import time

    from . import correlation, data, fdps, regimes as regimes_mod

    print("=== Cargando datos pre-procesados ===")
    prices_hist, returns_hist = data.load_or_fetch()
    regimes_hist, P_trans = regimes_mod.load_or_compute(returns_hist)
    fits, _ = fdps.load_or_compute(returns_hist, regimes_hist)
    covs, _ = correlation.load_or_compute(returns_hist, regimes_hist)
    print()

    initial_prices = prices_hist.iloc[-1].values  # último precio observado
    print(f"Precios iniciales (último día histórico, {prices_hist.index[-1].date()}):")
    for t, p in zip(config.TICKER_LIST, initial_prices):
        print(f"  {config.TICKERS[t]:<18} {p:8.2f}")
    print()

    print("=== Generando trayectorias ===")
    print(f"  n_paths = {config.N_PATHS}")
    print(f"  T (días) = {config.T_MAX_DAYS}")
    print(f"  seed = {config.SEED}")
    t0 = time.time()
    sim_regimes, sim_returns, sim_prices = load_or_compute(
        initial_prices, fits, covs, P_trans, force=True,
    )
    elapsed = time.time() - t0
    print(f"  Tiempo: {elapsed:.1f} s")
    print()

    print("=== Validación de dimensiones ===")
    print(f"  regimes: {sim_regimes.shape}")
    print(f"  returns: {sim_returns.shape}")
    print(f"  prices:  {sim_prices.shape}")
    print()

    print("=== Validación: proporción de regímenes simulados ===")
    pct_estresado = (sim_regimes == ESTRESADO).mean() * 100
    print(f"  estresado simulado: {pct_estresado:.1f}%  (esperado ~25%)")
    print()

    print("=== Validación: marginales empíricas vs históricas ===")
    print(f"{'activo':<18} {'régimen':<10} {'μ hist':>10} {'μ sim':>10} {'σ hist':>10} {'σ sim':>10}")
    for i, ticker in enumerate(config.TICKER_LIST):
        for regime_id, regime_name in REGIME_NAMES.items():
            mask_hist = regimes_hist.values == regime_id
            r_hist = returns_hist.loc[regimes_hist.index, ticker].values[mask_hist]
            mask_sim = sim_regimes == regime_id
            r_sim = sim_returns[..., i][mask_sim]
            print(
                f"{config.TICKERS[ticker]:<18} {regime_name:<10} "
                f"{r_hist.mean()*100:>9.3f}% {r_sim.mean()*100:>9.3f}% "
                f"{r_hist.std()*100:>9.3f}% {r_sim.std()*100:>9.3f}%"
            )
    print()

    print("=== Validación: matriz de correlación empírica simulada ===")
    activos = [config.TICKERS[t] for t in config.TICKER_LIST]
    for regime_id, regime_name in REGIME_NAMES.items():
        mask = sim_regimes == regime_id
        r_sim_flat = sim_returns[mask]
        corr_sim = np.corrcoef(r_sim_flat, rowvar=False)
        sigma_hist = covs[regime_name]
        sd = np.sqrt(np.diag(sigma_hist))
        corr_hist = sigma_hist / np.outer(sd, sd)
        max_diff = np.max(np.abs(corr_sim - corr_hist))
        print(f"  Régimen {regime_name}: max |corr_sim - corr_hist| = {max_diff:.3f}")
    print()

    print("=== Archivos guardados ===")
    size_mb = TRAJECTORIES_PATH.stat().st_size / (1024 * 1024)
    print(f"  {TRAJECTORIES_PATH} ({size_mb:.1f} MB)")
