"""
Etapa 6: Motor 2, ejecutor de estrategia de inversión.

Toma una matriz de retornos simulados (Motor 1) y aplica la estrategia
definida por (W, T, S, rebal_freq) sobre cada uno de los paths.

Implementación: tracking activo por activo. Cada activo tiene su propio
V_i,t que evoluciona con su retorno; el rebalanceo periódico redistribuye
V_total a los pesos objetivo W; el stop-loss congela el path en cash.

Funciones públicas:
    apply_strategy(returns, W, T, S, V0, rebal_freq) -> dict con métricas por path
"""

from __future__ import annotations

from typing import Optional

import numpy as np

from . import config


def apply_strategy(
    returns: np.ndarray,
    W: np.ndarray | list,
    T: int,
    S: Optional[float] = None,
    V0: float = config.V0,
    rebal_freq: int = config.REBAL_FREQ,
) -> dict:
    """Aplica una estrategia sobre los caminos simulados.

    Args:
        returns: tensor (n_paths × T_max × n_assets) de retornos log diarios.
        W: vector (n_assets,) de pesos del portafolio (Σwᵢ = 1).
        T: horizonte en días bursátiles (T ≤ T_max).
        S: umbral de stop-loss (% de pérdida sobre V0). None = desactivado.
        V0: capital inicial en USD.
        rebal_freq: cada cuántos días rebalancear (0 o None = sin rebalanceo).

    Returns:
        Dict con:
            - VF (n_paths,): valor final del portafolio
            - MDD (n_paths,): máximo drawdown (≤ 0)
            - V_history (n_paths × T+1): valor diario
            - Stop_activated (n_paths,): bool, si se activó stop-loss
            - Stop_day (n_paths,): día de activación (-1 si no)
    """
    n_paths, T_max, n_assets = returns.shape
    if T > T_max:
        raise ValueError(f"T={T} excede T_max={T_max} de las trayectorias")

    W = np.asarray(W, dtype=np.float64)
    if W.shape != (n_assets,):
        raise ValueError(f"W debe tener shape ({n_assets},), recibido {W.shape}")
    if not np.isclose(W.sum(), 1.0):
        raise ValueError(f"W debe sumar 1, suma={W.sum()}")

    returns_T = returns[:, :T, :]

    # Estado: capital por activo y por path
    V_assets = np.tile(V0 * W, (n_paths, 1)).astype(np.float64)

    # Trayectoria de valor total
    V_history = np.empty((n_paths, T + 1), dtype=np.float64)
    V_history[:, 0] = V0

    # Estado de drawdown
    V_max_running = np.full(n_paths, V0)
    DD_min = np.zeros(n_paths)

    # Estado de stop-loss
    Stop = np.zeros(n_paths, dtype=bool)
    Stop_day = np.full(n_paths, -1, dtype=np.int32)
    stop_threshold = -np.inf if S is None else V0 * (1.0 - S)

    do_rebal = rebal_freq is not None and rebal_freq > 0

    for t in range(T):
        active = ~Stop

        if not active.any():
            # Todos los paths detenidos. Mantener V constante hasta el final.
            V_history[:, t + 1:] = V_history[:, t][:, None]
            break

        # Aplicar retornos del día (sólo paths activos)
        r_t = returns_T[:, t, :]
        V_assets[active] = V_assets[active] * np.exp(r_t[active])

        # Valor total
        V_total = V_assets.sum(axis=1)
        # Paths detenidos retienen su último valor (cash)
        V_total[Stop] = V_history[Stop, t]

        # Actualizar drawdown
        V_max_running = np.maximum(V_max_running, V_total)
        DD_t = V_total / V_max_running - 1.0
        DD_min = np.minimum(DD_min, DD_t)

        # Verificar stop-loss
        new_stops = active & (V_total < stop_threshold)
        if new_stops.any():
            Stop |= new_stops
            Stop_day[new_stops] = t

        # Rebalanceo periódico (paths aún activos)
        if do_rebal and (t + 1) % rebal_freq == 0:
            still_active = ~Stop
            if still_active.any():
                V_assets[still_active] = V_total[still_active, None] * W[None, :]

        V_history[:, t + 1] = V_total

    VF = V_history[:, T]

    return {
        "VF": VF,
        "MDD": DD_min,
        "V_history": V_history,
        "Stop_activated": Stop.copy(),
        "Stop_day": Stop_day.copy(),
        "W": W,
        "T": T,
        "S": S,
        "V0": V0,
    }


if __name__ == "__main__":
    from . import correlation, data, fdps, motor1, regimes as regimes_mod

    print("=== Cargando trayectorias del Motor 1 ===")
    prices_hist, returns_hist = data.load_or_fetch()
    regimes_hist, P_trans = regimes_mod.load_or_compute(returns_hist)
    fits, _ = fdps.load_or_compute(returns_hist, regimes_hist)
    covs, _ = correlation.load_or_compute(returns_hist, regimes_hist)

    initial_prices = prices_hist.iloc[-1].values
    sim_regimes, sim_returns, sim_prices = motor1.load_or_compute(
        initial_prices, fits, covs, P_trans,
    )
    print(f"  shape returns: {sim_returns.shape}")
    print()

    # Test 1: W=(1,0,0,0,0), sin stop-loss, T=252.
    # VF / V0 debe coincidir con exp(sum(r_soja_252))
    print("=== Test 1: W=(1,0,0,0,0), sin stop-loss ===")
    W = np.array([1.0, 0.0, 0.0, 0.0, 0.0])
    T = 252
    out = apply_strategy(sim_returns, W, T, S=None, rebal_freq=0)

    expected_VF = config.V0 * np.exp(sim_returns[:, :T, 0].sum(axis=1))
    actual_VF = out["VF"]
    max_err = np.max(np.abs(actual_VF - expected_VF) / expected_VF)
    print(f"  Max error relativo VF vs esperado (soja pura): {max_err:.2e}")
    print(f"  E[VF]: {actual_VF.mean():,.0f}")
    print(f"  Stop activado en: {out['Stop_activated'].sum()} paths (esperado 0)")
    print()

    # Test 2: equiponderado sin stop-loss
    print("=== Test 2: Equiponderado (control), 1 año, sin stop-loss ===")
    W = np.full(5, 0.20)
    out = apply_strategy(sim_returns, W, T=252, S=None)
    print(f"  E[VF]:       {out['VF'].mean():>10,.0f}")
    print(f"  Mediana:     {np.median(out['VF']):>10,.0f}")
    print(f"  P5:          {np.percentile(out['VF'], 5):>10,.0f}")
    print(f"  P95:         {np.percentile(out['VF'], 95):>10,.0f}")
    print(f"  MDD prom:    {out['MDD'].mean()*100:>9.2f}%")
    print(f"  P(pérdida):  {(out['VF'] < config.V0).mean()*100:>9.1f}%")
    print(f"  Stops:       {out['Stop_activated'].sum()} (esperado 0)")
    print()

    # Test 3: stop-loss agresivo (5%) — debería activarse en muchos paths
    print("=== Test 3: Equiponderado, 1 año, stop-loss 5% (agresivo) ===")
    out = apply_strategy(sim_returns, W, T=252, S=0.05)
    n_stops = out['Stop_activated'].sum()
    print(f"  Stops activados: {n_stops} de {len(out['VF'])} paths ({n_stops/len(out['VF'])*100:.1f}%)")
    print(f"  E[VF]:           {out['VF'].mean():>10,.0f}")
    print(f"  P5:              {np.percentile(out['VF'], 5):>10,.0f}")
    print()

    # Test 4: stop-loss razonable (15%)
    print("=== Test 4: Equiponderado, 1 año, stop-loss 15% ===")
    out = apply_strategy(sim_returns, W, T=252, S=0.15)
    n_stops = out['Stop_activated'].sum()
    print(f"  Stops activados: {n_stops} de {len(out['VF'])} paths ({n_stops/len(out['VF'])*100:.1f}%)")
    print(f"  E[VF]:           {out['VF'].mean():>10,.0f}")
    print(f"  Mediana:         {np.median(out['VF']):>10,.0f}")
    print(f"  P5:              {np.percentile(out['VF'], 5):>10,.0f}")
    print(f"  MDD prom:        {out['MDD'].mean()*100:>9.2f}%")
    print(f"  P(pérdida):      {(out['VF'] < config.V0).mean()*100:>9.1f}%")
