"""
Etapa 10: pipeline end-to-end del TP4.

Ejecuta todas las etapas en secuencia:
    1. Carga de datos
    2. Clasificación de regímenes y estimación Markov
    3. Ajuste de FDPs t-Student por activo y régimen
    4. Matrices de covarianza y descomposición de Cholesky
    5. Generación de trayectorias (Motor 1)
    6-8. Aplicación de estrategia (Motor 2) sobre los 8 escenarios + métricas
    9. Generación de gráficos

Uso:
    python3 -m code.main

Si los archivos cacheados existen en data/ y results/, las etapas iniciales
se cargan del disco. Para forzar recálculo: borrar los archivos en data/.
"""

from __future__ import annotations

import time

from . import (
    config,
    correlation,
    data,
    fdps,
    metrics,
    motor1,
    plots,
    regimes as regimes_mod,
    scenarios,
)


def main() -> None:
    print("=" * 70)
    print(" TP4 — Simulación Monte Carlo de portafolio agroexportador argentino")
    print("=" * 70)
    t_start = time.time()

    # ---------- Etapa 1: datos ----------
    print("\n[1/9] Cargando precios y retornos diarios…")
    prices_hist, returns_hist = data.load_or_fetch()
    print(f"      {len(prices_hist)} días, {len(prices_hist.columns)} activos")
    print(f"      Rango: {prices_hist.index[0].date()} a {prices_hist.index[-1].date()}")

    # ---------- Etapa 2: regímenes ----------
    print("\n[2/9] Clasificando regímenes y estimando matriz Markov…")
    regimes_hist, P_trans = regimes_mod.load_or_compute(returns_hist)
    pct_estresado = (regimes_hist == regimes_mod.ESTRESADO).mean() * 100
    print(f"      {pct_estresado:.1f}% días estresados, persistencia {P_trans[0,0]:.3f}/{P_trans[1,1]:.3f}")

    # ---------- Etapa 3: FDPs ----------
    print("\n[3/9] Ajustando FDPs t-Student por activo y régimen…")
    fits, val = fdps.load_or_compute(returns_hist, regimes_hist)
    t_wins = (val["delta_aic_n_minus_t"] > 0).sum()
    print(f"      t-Student gana a Normal por AIC en {t_wins}/{len(val)} casos")

    # ---------- Etapa 4: correlación ----------
    print("\n[4/9] Calculando matrices de covarianza y descomposición Cholesky…")
    covs, chols = correlation.load_or_compute(returns_hist, regimes_hist)
    print(f"      Matrices Σ y L generadas para los 2 regímenes")

    # ---------- Etapa 5: Motor 1 ----------
    print("\n[5/9] Generando trayectorias (Motor 1)…")
    initial_prices = prices_hist.iloc[-1].values
    sim_regimes, sim_returns, sim_prices = motor1.load_or_compute(
        initial_prices, fits, covs, P_trans,
    )
    print(f"      {sim_returns.shape[0]} caminos × {sim_returns.shape[1]} días × {sim_returns.shape[2]} activos")

    # ---------- Etapas 6-8: escenarios ----------
    print("\n[6-8/9] Corriendo los 8 escenarios y calculando métricas…")
    metrics_df, weights_used = scenarios.run_all_scenarios(sim_returns, returns_hist)
    scenarios.save_results(metrics_df, weights_used)
    print(f"      Resultados guardados en {scenarios.SCENARIOS_METRICS_PATH}")

    # ---------- Etapa 9: gráficos ----------
    print("\n[9/9] Generando gráficos…")
    plots.generate_all(sim_returns, returns_hist, metrics_df)

    # ---------- Resumen final ----------
    elapsed = time.time() - t_start
    print("\n" + "=" * 70)
    print(" RESUMEN")
    print("=" * 70)

    cols = ["id", "name", "mean_VF", "Sharpe", "MDD_mean", "P_loss"]
    summary = metrics_df[cols].copy()
    summary["mean_VF"] = summary["mean_VF"].apply(lambda x: f"{x:>10,.0f}")
    summary["Sharpe"] = summary["Sharpe"].apply(lambda x: f"{x:>5.2f}")
    summary["MDD_mean"] = summary["MDD_mean"].apply(lambda x: f"{x:>7.1%}")
    summary["P_loss"] = summary["P_loss"].apply(lambda x: f"{x:>7.1%}")
    print(summary.to_string(index=False))

    winner = scenarios.recommend_winner(metrics_df, max_p_loss=0.40)
    print(f"\nRECOMENDACIÓN (máx Sharpe con P_loss ≤ 40%):")
    print(f"  #{int(winner['id'])} - {winner['name']}")
    print(f"  Sharpe = {winner['Sharpe']:.2f} | E[VF] = ${winner['mean_VF']:,.0f}")
    print(f"  MDD = {winner['MDD_mean']:.1%} | P(pérdida) = {winner['P_loss']:.1%}")
    print(f"  Pesos: {winner['W_str']}")

    print(f"\nPipeline completo en {elapsed:.1f} segundos.")


if __name__ == "__main__":
    main()
