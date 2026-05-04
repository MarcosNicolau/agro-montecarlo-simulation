"""
Etapa 8: definición de los 8 escenarios + cálculo de pesos Markowitz +
orquestador que corre Motor 2 + métricas para todos los escenarios.

Escenarios definidos según el plan del TP4. Los pesos de los escenarios
2 (mínima varianza) y 3 (máximo Sharpe) se calculan analíticamente con
optimización con restricciones (long-only, suma a 1) sobre la covarianza
histórica total.

Funciones públicas:
    compute_markowitz_weights(returns_hist) -> (w_minvar, w_maxsharpe)
    run_all_scenarios(sim_returns, returns_hist) -> pd.DataFrame
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from . import config, metrics, motor2

TRADING_DAYS = 252

SCENARIOS_DEF = [
    {"id": 1, "name": "Equiponderado (control)",
     "W": np.full(5, 0.20),                      "T": 252, "S": None},
    {"id": 2, "name": "Mínima varianza (Markowitz)",
     "W": "min_var",                             "T": 252, "S": None},
    {"id": 3, "name": "Máximo Sharpe (Markowitz)",
     "W": "max_sharpe",                          "T": 252, "S": None},
    {"id": 4, "name": "100% Soja + SL 15%",
     "W": np.array([1.0, 0.0, 0.0, 0.0, 0.0]),   "T": 252, "S": 0.15},
    {"id": 5, "name": "Granero (33/33/33 granos)",
     "W": np.array([1/3, 1/3, 1/3, 0.0, 0.0]),   "T": 252, "S": None},
    {"id": 6, "name": "Hedge ganadero (50/50)",
     "W": np.array([0.125, 0.125, 0.125, 0.125, 0.50]), "T": 252, "S": None},
    {"id": 7, "name": "Equiponderado + SL 15%",
     "W": np.full(5, 0.20),                      "T": 252, "S": 0.15},
    {"id": 8, "name": "Hedge ganadero 3 años + SL 20%",
     "W": np.array([0.125, 0.125, 0.125, 0.125, 0.50]), "T": 756, "S": 0.20},
]

SCENARIOS_METRICS_PATH = config.RESULTS_DIR / "scenarios_metrics.parquet"
SCENARIOS_WEIGHTS_PATH = config.RESULTS_DIR / "scenarios_weights.json"


def _min_variance_weights(sigma: np.ndarray) -> np.ndarray:
    """Pesos del portafolio de mínima varianza, long-only, suma 1."""
    n = sigma.shape[0]
    x0 = np.ones(n) / n
    constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1.0}]
    bounds = [(0.0, 1.0)] * n

    def objective(w):
        return float(w @ sigma @ w)

    result = minimize(objective, x0, method="SLSQP", constraints=constraints, bounds=bounds)
    if not result.success:
        raise RuntimeError(f"Optimización mínima varianza falló: {result.message}")
    return result.x


def _max_sharpe_weights(mu: np.ndarray, sigma: np.ndarray, rf: float = 0.0) -> np.ndarray:
    """Pesos del portafolio de máximo Sharpe, long-only, suma 1."""
    n = sigma.shape[0]
    x0 = np.ones(n) / n
    constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1.0}]
    bounds = [(0.0, 1.0)] * n

    def objective(w):
        ret = float(w @ mu)
        vol = float(np.sqrt(w @ sigma @ w))
        if vol < 1e-10:
            return 1e10
        return -(ret - rf) / vol  # maximizar Sharpe = minimizar -Sharpe

    result = minimize(objective, x0, method="SLSQP", constraints=constraints, bounds=bounds)
    if not result.success:
        raise RuntimeError(f"Optimización máximo Sharpe falló: {result.message}")
    return result.x


def compute_markowitz_weights(returns_hist: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Pesos Markowitz sobre retornos diarios anualizados.

    Usa covarianza histórica completa (sin separar regímenes), que es la
    convención estándar en la industria.
    """
    daily_returns = returns_hist[config.TICKER_LIST].values
    mu_annual = daily_returns.mean(axis=0) * TRADING_DAYS
    sigma_annual = np.cov(daily_returns, rowvar=False) * TRADING_DAYS

    w_minvar = _min_variance_weights(sigma_annual)
    w_maxsharpe = _max_sharpe_weights(mu_annual, sigma_annual)
    return w_minvar, w_maxsharpe


def _resolve_weights(
    spec: np.ndarray | str,
    w_minvar: np.ndarray,
    w_maxsharpe: np.ndarray,
) -> np.ndarray:
    if isinstance(spec, str):
        if spec == "min_var":
            return w_minvar
        if spec == "max_sharpe":
            return w_maxsharpe
        raise ValueError(f"Spec de pesos desconocido: {spec}")
    return np.asarray(spec, dtype=np.float64)


def run_all_scenarios(
    sim_returns: np.ndarray,
    returns_hist: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    """Corre los 8 escenarios y devuelve DataFrame con métricas + dict con pesos."""
    w_minvar, w_maxsharpe = compute_markowitz_weights(returns_hist)

    rows = []
    weights_used = {}
    for scn in SCENARIOS_DEF:
        W = _resolve_weights(scn["W"], w_minvar, w_maxsharpe)

        out = motor2.apply_strategy(
            sim_returns,
            W=W,
            T=scn["T"],
            S=scn["S"],
        )
        m = metrics.compute_metrics(out)

        # Marcar info del escenario
        m["id"] = scn["id"]
        m["name"] = scn["name"]
        m["T_days"] = scn["T"]
        m["S_param"] = scn["S"] if scn["S"] is not None else 0.0
        m["W_str"] = ", ".join(f"{w:.2%}" for w in W)
        rows.append(m)

        weights_used[scn["id"]] = {
            "name": scn["name"],
            "W": W.tolist(),
            "tickers": config.TICKER_LIST,
            "T": scn["T"],
            "S": scn["S"],
        }

    df = pd.DataFrame(rows)
    return df, weights_used


def save_results(df: pd.DataFrame, weights: dict) -> None:
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(SCENARIOS_METRICS_PATH)
    with SCENARIOS_WEIGHTS_PATH.open("w") as f:
        json.dump(weights, f, indent=2)


def load_results() -> tuple[pd.DataFrame, dict]:
    df = pd.read_parquet(SCENARIOS_METRICS_PATH)
    with SCENARIOS_WEIGHTS_PATH.open() as f:
        weights = json.load(f)
    return df, weights


def recommend_winner(df: pd.DataFrame, max_p_loss: float = 0.40) -> pd.Series:
    """Aplica criterio multicriterio: max Sharpe entre escenarios con P_loss <= max_p_loss."""
    eligible = df[df["P_loss"] <= max_p_loss]
    if eligible.empty:
        eligible = df  # si nadie cumple, devolvemos el de mejor Sharpe global
    winner = eligible.sort_values("Sharpe", ascending=False).iloc[0]
    return winner


if __name__ == "__main__":
    import time

    from . import correlation, data, fdps, motor1, regimes as regimes_mod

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

    print("=== Calculando pesos Markowitz ===")
    w_minvar, w_maxsharpe = compute_markowitz_weights(returns_hist)
    activos = [config.TICKERS[t] for t in config.TICKER_LIST]
    print(f"  Mínima varianza: {dict(zip(activos, np.round(w_minvar, 4)))}")
    print(f"  Máximo Sharpe:   {dict(zip(activos, np.round(w_maxsharpe, 4)))}")
    print()

    print("=== Corriendo los 8 escenarios ===")
    t0 = time.time()
    df, weights_used = run_all_scenarios(sim_returns, returns_hist)
    elapsed = time.time() - t0
    print(f"  Tiempo: {elapsed:.1f} s")
    print()

    print("=== Tabla comparativa ===")
    cols = ["id", "name", "T_days", "S_param", "mean_VF", "P5", "P95", "Sharpe", "MDD_mean", "VaR_95", "P_loss", "stop_rate"]
    df_show = df[cols].copy()
    df_show["mean_VF"] = df_show["mean_VF"].apply(lambda x: f"{x:>10,.0f}")
    df_show["P5"] = df_show["P5"].apply(lambda x: f"{x:>10,.0f}")
    df_show["P95"] = df_show["P95"].apply(lambda x: f"{x:>10,.0f}")
    df_show["VaR_95"] = df_show["VaR_95"].apply(lambda x: f"{x:>10,.0f}")
    df_show["MDD_mean"] = df_show["MDD_mean"].apply(lambda x: f"{x:>7.1%}")
    df_show["P_loss"] = df_show["P_loss"].apply(lambda x: f"{x:>7.1%}")
    df_show["stop_rate"] = df_show["stop_rate"].apply(lambda x: f"{x:>6.1%}")
    df_show["Sharpe"] = df_show["Sharpe"].apply(lambda x: f"{x:>5.2f}")
    print(df_show.to_string(index=False))
    print()

    save_results(df, weights_used)

    print("=== Recomendación final ===")
    winner = recommend_winner(df, max_p_loss=0.40)
    print(f"  Criterio: máximo Sharpe entre escenarios con P_loss <= 40%")
    print(f"  Ganador: #{winner['id']} - {winner['name']}")
    print(f"    E[VF]:    {winner['mean_VF']:>10,.0f}")
    print(f"    Sharpe:   {winner['Sharpe']:>10.2f}")
    print(f"    MDD:      {winner['MDD_mean']*100:>9.1f}%")
    print(f"    P(pérd):  {winner['P_loss']*100:>9.1f}%")
    print(f"    Pesos:    {winner['W_str']}")
    print()

    print("=== Archivos guardados ===")
    print(f"  {SCENARIOS_METRICS_PATH} ({SCENARIOS_METRICS_PATH.stat().st_size // 1024} KB)")
    print(f"  {SCENARIOS_WEIGHTS_PATH} ({SCENARIOS_WEIGHTS_PATH.stat().st_size // 1024} KB)")
