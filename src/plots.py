"""
Etapa 9: gráficos para el paper y la presentación.

Genera 6 gráficos clave:
    01_trajectories.png      - abanicos por escenario
    02_vf_histograms.png     - histogramas de VF
    03_metrics_comparison.png - barras comparativas
    04_drawdown_evolution.png - drawdown en el tiempo
    05_risk_return_scatter.png - scatter riesgo-retorno
    06_returns_validation.png - validación histórico vs simulado
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config, motor2, scenarios

PLOTS_DIR = config.RESULTS_DIR / "plots"

# Configuración matplotlib
plt.rcParams["figure.dpi"] = 110
plt.rcParams["savefig.dpi"] = 130
plt.rcParams["font.size"] = 9
plt.rcParams["axes.grid"] = True
plt.rcParams["grid.alpha"] = 0.3


def _ensure_plots_dir() -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def _run_scenarios_for_plotting(
    sim_returns: np.ndarray, returns_hist: pd.DataFrame
) -> tuple[list[dict], list[str], list[int], list[float | None]]:
    """Re-corre los 8 escenarios y devuelve outputs completos (con V_history)."""
    w_minvar, w_maxsharpe = scenarios.compute_markowitz_weights(returns_hist)
    outputs, names, Ts, Ss = [], [], [], []
    for scn in scenarios.SCENARIOS_DEF:
        W = scenarios._resolve_weights(scn["W"], w_minvar, w_maxsharpe)
        out = motor2.apply_strategy(sim_returns, W, scn["T"], scn["S"])
        outputs.append(out)
        names.append(f"{scn['id']}. {scn['name']}")
        Ts.append(scn["T"])
        Ss.append(scn["S"])
    return outputs, names, Ts, Ss


def plot_trajectories_fan(
    outputs: list[dict],
    names: list[str],
    n_show: int = 80,
    seed: int = 0,
) -> None:
    """Una figura con 8 subplots: trayectorias por escenario."""
    rng = np.random.default_rng(seed)
    fig, axes = plt.subplots(2, 4, figsize=(18, 9), sharey=False)
    axes = axes.flatten()

    for ax, out, name in zip(axes, outputs, names):
        V_history = out["V_history"]
        n_paths, T_plus_1 = V_history.shape
        T = T_plus_1 - 1
        days = np.arange(T_plus_1)

        # Sample trayectorias
        sample_ids = rng.choice(n_paths, size=min(n_show, n_paths), replace=False)
        for k in sample_ids:
            ax.plot(days, V_history[k], color="steelblue", alpha=0.06, lw=0.6)

        # Bandas
        p5 = np.percentile(V_history, 5, axis=0)
        p50 = np.percentile(V_history, 50, axis=0)
        p95 = np.percentile(V_history, 95, axis=0)
        ax.plot(days, p50, color="darkblue", lw=1.6, label="Mediana")
        ax.plot(days, p5, color="firebrick", lw=1.2, ls="--", label="P5")
        ax.plot(days, p95, color="darkgreen", lw=1.2, ls="--", label="P95")

        # Línea horizontal V0
        ax.axhline(config.V0, color="black", lw=0.7, alpha=0.6)

        ax.set_title(name, fontsize=9)
        ax.set_xlabel("día bursátil")
        ax.set_ylabel("Valor portafolio (USD)")
        ax.legend(fontsize=7, loc="upper left")

    fig.suptitle("Trayectorias simuladas del portafolio por escenario", fontsize=13)
    fig.tight_layout()
    out_path = PLOTS_DIR / "01_trajectories.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"  guardado: {out_path}")


def plot_vf_histograms(outputs: list[dict], names: list[str]) -> None:
    """Grid 2×4 con histogramas de VF por escenario."""
    fig, axes = plt.subplots(2, 4, figsize=(18, 8), sharex=False, sharey=False)
    axes = axes.flatten()

    for ax, out, name in zip(axes, outputs, names):
        VF = out["VF"]
        ax.hist(VF, bins=80, color="steelblue", alpha=0.7, edgecolor="white", lw=0.4)
        ax.axvline(config.V0, color="black", lw=1.0, label="V₀")
        ax.axvline(VF.mean(), color="darkgreen", lw=1.2, ls="--", label="E[VF]")
        ax.axvline(np.percentile(VF, 5), color="firebrick", lw=1.0, ls=":", label="P5")
        ax.set_title(name, fontsize=9)
        ax.set_xlabel("Valor final (USD)")
        ax.set_ylabel("Frecuencia")
        ax.legend(fontsize=7, loc="upper right")

    fig.suptitle("Distribución del valor final del portafolio (VF) por escenario", fontsize=13)
    fig.tight_layout()
    out_path = PLOTS_DIR / "02_vf_histograms.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"  guardado: {out_path}")


def plot_metrics_comparison(df: pd.DataFrame) -> None:
    """Barras agrupadas: Sharpe, MDD, P_loss por escenario."""
    fig, axes = plt.subplots(3, 1, figsize=(14, 10), sharex=True)

    labels = [f"{int(r['id'])}. {r['name'][:30]}" for _, r in df.iterrows()]
    x = np.arange(len(df))

    # Sharpe
    bars = axes[0].bar(x, df["Sharpe"], color="steelblue", edgecolor="white")
    axes[0].axhline(0, color="black", lw=0.7)
    axes[0].set_ylabel("Sharpe ratio")
    axes[0].set_title("Sharpe ratio por escenario")
    for bar, val in zip(bars, df["Sharpe"]):
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                     f"{val:.2f}", ha="center", va="bottom", fontsize=8)

    # MDD
    bars = axes[1].bar(x, df["MDD_mean"] * 100, color="firebrick", edgecolor="white")
    axes[1].set_ylabel("Máximo Drawdown promedio (%)")
    axes[1].set_title("Máximo drawdown promedio por escenario")
    for bar, val in zip(bars, df["MDD_mean"] * 100):
        axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                     f"{val:.1f}%", ha="center", va="top", fontsize=8)

    # P(pérdida)
    bars = axes[2].bar(x, df["P_loss"] * 100, color="darkorange", edgecolor="white")
    axes[2].set_ylabel("Probabilidad de pérdida (%)")
    axes[2].set_title("Probabilidad de pérdida por escenario")
    axes[2].set_xticks(x)
    axes[2].set_xticklabels(labels, rotation=30, ha="right", fontsize=8)
    for bar, val in zip(bars, df["P_loss"] * 100):
        axes[2].text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                     f"{val:.1f}%", ha="center", va="bottom", fontsize=8)

    fig.suptitle("Comparación de métricas entre escenarios", fontsize=13)
    fig.tight_layout()
    out_path = PLOTS_DIR / "03_metrics_comparison.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"  guardado: {out_path}")


def plot_drawdown_evolution(outputs: list[dict], names: list[str]) -> None:
    """Drawdown promedio en el tiempo, una línea por escenario."""
    fig, ax = plt.subplots(figsize=(13, 6))

    cmap = plt.get_cmap("tab10")
    for i, (out, name) in enumerate(zip(outputs, names)):
        V_history = out["V_history"]
        # Drawdown vs running max
        running_max = np.maximum.accumulate(V_history, axis=1)
        drawdown = V_history / running_max - 1.0
        avg_dd = drawdown.mean(axis=0)
        days = np.arange(len(avg_dd))
        ax.plot(days, avg_dd * 100, color=cmap(i), lw=1.5, label=name)

    ax.axhline(0, color="black", lw=0.5)
    ax.set_xlabel("día bursátil")
    ax.set_ylabel("Drawdown promedio (%)")
    ax.set_title("Evolución del drawdown promedio por escenario")
    ax.legend(loc="lower left", fontsize=8)

    fig.tight_layout()
    out_path = PLOTS_DIR / "04_drawdown_evolution.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"  guardado: {out_path}")


def plot_risk_return_scatter(df: pd.DataFrame) -> None:
    """Cada escenario en plano (riesgo, retorno)."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # Plot 1: ann_vol vs ann_return
    ax = axes[0]
    ax.scatter(df["ann_vol"] * 100, df["ann_return"] * 100, s=120, c="steelblue", edgecolor="black")
    for _, r in df.iterrows():
        ax.annotate(f"{int(r['id'])}", (r["ann_vol"] * 100, r["ann_return"] * 100),
                    xytext=(5, 5), textcoords="offset points", fontsize=10, fontweight="bold")
    ax.set_xlabel("Volatilidad anualizada (%)")
    ax.set_ylabel("Retorno anualizado (%)")
    ax.set_title("Riesgo vs Retorno (frontera empírica)")
    ax.axhline(0, color="black", lw=0.5)

    # Plot 2: P_loss vs Sharpe
    ax = axes[1]
    ax.scatter(df["P_loss"] * 100, df["Sharpe"], s=120, c="firebrick", edgecolor="black")
    for _, r in df.iterrows():
        ax.annotate(f"{int(r['id'])}", (r["P_loss"] * 100, r["Sharpe"]),
                    xytext=(5, 5), textcoords="offset points", fontsize=10, fontweight="bold")
    ax.set_xlabel("Probabilidad de pérdida (%)")
    ax.set_ylabel("Sharpe ratio")
    ax.set_title("P(pérdida) vs Sharpe ratio")
    ax.axhline(0, color="black", lw=0.5)

    fig.suptitle("Comparación riesgo-retorno entre escenarios", fontsize=13)
    fig.tight_layout()
    out_path = PLOTS_DIR / "05_risk_return_scatter.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"  guardado: {out_path}")


def plot_returns_validation(sim_returns: np.ndarray, returns_hist: pd.DataFrame) -> None:
    """Histogramas de retornos históricos vs simulados por activo (validación de Motor 1)."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 8))
    axes = axes.flatten()

    for i, ticker in enumerate(config.TICKER_LIST):
        ax = axes[i]
        hist = returns_hist[ticker].values
        # Para hacer comparable, sampleamos del simulado el mismo nro de obs
        sim_flat = sim_returns[..., i].flatten()
        sample_size = min(len(hist), len(sim_flat))
        sim_sample = np.random.default_rng(0).choice(sim_flat, size=sample_size, replace=False)

        bins = np.linspace(-0.20, 0.20, 80)
        ax.hist(hist, bins=bins, density=True, alpha=0.5, color="steelblue", label="Histórico")
        ax.hist(sim_sample, bins=bins, density=True, alpha=0.5, color="firebrick", label="Simulado")
        ax.set_title(f"{config.TICKERS[ticker]} ({ticker})", fontsize=10)
        ax.set_xlabel("Retorno log diario")
        ax.set_ylabel("Densidad")
        ax.legend(fontsize=8)

    axes[-1].axis("off")
    fig.suptitle("Validación: distribución de retornos histórica vs simulada", fontsize=13)
    fig.tight_layout()
    out_path = PLOTS_DIR / "06_returns_validation.png"
    fig.savefig(out_path)
    plt.close(fig)
    print(f"  guardado: {out_path}")


def generate_all(
    sim_returns: np.ndarray,
    returns_hist: pd.DataFrame,
    metrics_df: pd.DataFrame,
) -> None:
    _ensure_plots_dir()
    print("Re-ejecutando escenarios para obtener V_history...")
    outputs, names, _, _ = _run_scenarios_for_plotting(sim_returns, returns_hist)

    print("\nGenerando gráficos...")
    plot_trajectories_fan(outputs, names)
    plot_vf_histograms(outputs, names)
    plot_metrics_comparison(metrics_df)
    plot_drawdown_evolution(outputs, names)
    plot_risk_return_scatter(metrics_df)
    plot_returns_validation(sim_returns, returns_hist)


if __name__ == "__main__":
    from . import correlation, data, fdps, motor1, regimes as regimes_mod

    print("=== Cargando todo el pipeline ===")
    prices_hist, returns_hist = data.load_or_fetch()
    regimes_hist, P_trans = regimes_mod.load_or_compute(returns_hist)
    fits, _ = fdps.load_or_compute(returns_hist, regimes_hist)
    covs, _ = correlation.load_or_compute(returns_hist, regimes_hist)
    initial_prices = prices_hist.iloc[-1].values
    sim_regimes, sim_returns, sim_prices = motor1.load_or_compute(
        initial_prices, fits, covs, P_trans,
    )
    metrics_df, _ = scenarios.load_results()

    generate_all(sim_returns, returns_hist, metrics_df)

    print(f"\nTodos los gráficos guardados en: {PLOTS_DIR}")
