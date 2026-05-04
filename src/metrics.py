"""
Etapa 7: cálculo de métricas resumen sobre la salida del Motor 2.

Para cada escenario, comprime los 10.000 caminos en un conjunto de métricas
escalares que permiten comparar entre escenarios. Las métricas cubren tres
dimensiones:

    - Retorno: mean_VF, median_VF, ann_return
    - Riesgo de cola: VaR_95, ES_95, P_loss, MDD_mean, MDD_p95
    - Riesgo ajustado: Sharpe ratio
    - Operativa: stop_rate, ann_vol

Funciones públicas:
    compute_metrics(strategy_output, V0, rf_annual) -> dict
"""

from __future__ import annotations

import numpy as np

from . import config

TRADING_DAYS_PER_YEAR = 252


def compute_metrics(
    strategy_output: dict,
    V0: float = config.V0,
    rf_annual: float = 0.0,
) -> dict:
    """Resumen estadístico del output de motor2.apply_strategy.

    Args:
        strategy_output: dict producido por apply_strategy.
        V0: capital inicial.
        rf_annual: tasa libre de riesgo anualizada para el cálculo de Sharpe.
                    0% por simplicidad; se puede pasar 0.04 (Treasury 10Y) si
                    se quiere ser estricto.
    """
    VF = strategy_output["VF"]
    V_history = strategy_output["V_history"]
    MDD = strategy_output["MDD"]
    Stop = strategy_output["Stop_activated"]
    T = strategy_output["T"]

    # ---------- Estadísticas de VF ----------
    mean_VF = float(VF.mean())
    median_VF = float(np.median(VF))
    P5 = float(np.percentile(VF, 5))
    P95 = float(np.percentile(VF, 95))

    # ---------- Riesgo de cola ----------
    VaR_95 = V0 - P5  # pérdida que no se supera con 95% de confianza
    losses_below_P5 = VF[VF < P5]
    ES_95 = (V0 - float(losses_below_P5.mean())) if len(losses_below_P5) > 0 else 0.0
    P_loss = float((VF < V0).mean())

    # ---------- Drawdown ----------
    MDD_mean = float(MDD.mean())
    # P95 del peor drawdown = el 5% peor de drawdowns (más negativos)
    MDD_p95 = float(np.percentile(MDD, 5))

    # ---------- Retornos anualizados y Sharpe (por path) ----------
    # Retornos diarios del portafolio: r_t = log(V_t / V_{t-1})
    # Para paths en stop-loss, los retornos posteriores son 0 (cash).
    log_V = np.log(V_history)
    log_returns = np.diff(log_V, axis=1)  # (n_paths × T)

    daily_means = log_returns.mean(axis=1)
    daily_stds = log_returns.std(axis=1)
    annualized_returns = daily_means * TRADING_DAYS_PER_YEAR
    annualized_vols = daily_stds * np.sqrt(TRADING_DAYS_PER_YEAR)

    # Sharpe ratio por path, luego promediar (con guardia para vol nula)
    safe_vols = np.where(annualized_vols > 1e-10, annualized_vols, np.nan)
    sharpes = (annualized_returns - rf_annual) / safe_vols
    sharpe_mean = float(np.nanmean(sharpes))

    # ---------- Operativa ----------
    stop_rate = float(Stop.mean())

    return {
        "T": T,
        "n_paths": len(VF),
        # Retorno
        "mean_VF": mean_VF,
        "median_VF": median_VF,
        "P5": P5,
        "P95": P95,
        "ann_return": float(annualized_returns.mean()),
        # Riesgo de cola
        "VaR_95": VaR_95,
        "ES_95": ES_95,
        "P_loss": P_loss,
        "MDD_mean": MDD_mean,
        "MDD_p95": MDD_p95,
        # Riesgo ajustado
        "Sharpe": sharpe_mean,
        "ann_vol": float(annualized_vols.mean()),
        # Operativa
        "stop_rate": stop_rate,
    }


def format_metrics_table(metrics_list: list[dict], scenario_names: list[str]) -> str:
    """Devuelve una tabla formateada en texto comparando varios escenarios."""
    cols = [
        ("Escenario", "{:<28}", lambda m, name: name),
        ("E[VF]", "{:>10,.0f}", lambda m, _: m["mean_VF"]),
        ("P5", "{:>10,.0f}", lambda m, _: m["P5"]),
        ("P95", "{:>10,.0f}", lambda m, _: m["P95"]),
        ("Sharpe", "{:>7.2f}", lambda m, _: m["Sharpe"]),
        ("MDD", "{:>7.1%}", lambda m, _: m["MDD_mean"]),
        ("VaR95", "{:>10,.0f}", lambda m, _: m["VaR_95"]),
        ("P(pérdida)", "{:>10.1%}", lambda m, _: m["P_loss"]),
        ("Stops", "{:>7.1%}", lambda m, _: m["stop_rate"]),
    ]
    # Header
    header = " | ".join(name for name, _, _ in cols).replace("Escenario", f"{'Escenario':<28}")
    lines = [header, "-" * len(header)]
    for m, name in zip(metrics_list, scenario_names):
        cells = []
        for _, fmt, getter in cols:
            try:
                cells.append(fmt.format(getter(m, name)))
            except Exception:
                cells.append("ERR")
        lines.append(" | ".join(cells))
    return "\n".join(lines)


if __name__ == "__main__":
    from . import correlation, data, fdps, motor1, motor2, regimes as regimes_mod

    print("=== Cargando datos pre-procesados ===")
    prices_hist, returns_hist = data.load_or_fetch()
    regimes_hist, P_trans = regimes_mod.load_or_compute(returns_hist)
    fits, _ = fdps.load_or_compute(returns_hist, regimes_hist)
    covs, _ = correlation.load_or_compute(returns_hist, regimes_hist)
    initial_prices = prices_hist.iloc[-1].values
    sim_regimes, sim_returns, sim_prices = motor1.load_or_compute(
        initial_prices, fits, covs, P_trans,
    )
    print()

    # Probar 3 escenarios para validar
    test_scenarios = [
        ("Control (equiponderado)", np.full(5, 0.20), 252, None),
        ("100% Soja", np.array([1.0, 0, 0, 0, 0]), 252, None),
        ("Hedge ganadero (50/50)", np.array([0.125, 0.125, 0.125, 0.125, 0.50]), 252, None),
        ("Equiponderado + SL 15%", np.full(5, 0.20), 252, 0.15),
        ("Hedge + SL 15%", np.array([0.125, 0.125, 0.125, 0.125, 0.50]), 252, 0.15),
    ]

    print("=== Métricas por escenario de prueba ===")
    metrics_list = []
    names = []
    for name, W, T, S in test_scenarios:
        out = motor2.apply_strategy(sim_returns, W, T, S=S)
        m = compute_metrics(out)
        metrics_list.append(m)
        names.append(name)

    print(format_metrics_table(metrics_list, names))
    print()

    print("=== Validaciones ===")
    # Sanity check: la mediana de VF para equipo debería estar cerca de la media (suponiendo poco skew)
    eq = metrics_list[0]
    print(f"  Control: |mean - median| / mean = {abs(eq['mean_VF'] - eq['median_VF']) / eq['mean_VF']:.1%}")

    # Sanity: VaR_95 debe ser positivo (es una pérdida)
    print(f"  Control: VaR_95 > 0: {eq['VaR_95'] > 0}")

    # Sanity: ES >= VaR (la cola peor es peor que el corte del 5%)
    print(f"  Control: ES_95 >= VaR_95: {eq['ES_95'] >= eq['VaR_95']}")

    # Sanity: con stop-loss 15%, MDD no debería ser peor que -15% en promedio
    sl = metrics_list[3]
    print(f"  Control + SL 15%: MDD_mean = {sl['MDD_mean']:.1%} (esperado >= -15% para activos del stop)")
    print(f"  Control + SL 15%: stop_rate = {sl['stop_rate']:.1%}")
