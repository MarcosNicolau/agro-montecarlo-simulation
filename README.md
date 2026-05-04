# TP4 — Simulación Monte Carlo aplicada a un caso de inversión

**Materia**: Simulación · **UTN FRBA** · **Grupo N° 10**

Implementación del cuarto trabajo práctico de la cátedra de Simulación. Se diseña un producto de inversión sobre el complejo agroexportador argentino y se busca la **combinación óptima de pesos, horizonte y stop-loss** mediante simulación Monte Carlo.

---

## ¿De qué va el TP?

Una sociedad de bolsa argentina (un ALyC) quiere ofrecer a sus clientes un portafolio profesional sobre cinco commodities del agro: **soja, maíz, trigo, aceite de soja y ganado**.

Para diseñar el producto hay que decidir:

- **W** — cómo repartir el capital entre los 5 productos (porcentajes que sumen 100%).
- **T** — por cuánto tiempo dejar la inversión (1, 2 o 3 años).
- **S** — un freno automático (stop-loss): si el portafolio cae más de S%, se vende todo.

**Pregunta**: ¿cuál combinación de `(W, T, S)` da el mejor resultado?

La simulación Monte Carlo nos permite responder esto generando 10.000 futuros posibles del mercado y probando 8 estrategias distintas sobre cada uno.

---

## Estructura del proyecto

```
tp4/
├── README.md                       # este archivo
├── docs/                           # documentación del trabajo
│   ├── 00_propuesta_breve.md       # propuesta de una página
│   ├── 00_propuesta_una_hoja.md    # versión más compacta
│   ├── 01_presentacion_de_tema.md  # versión extendida (referencia/paper)
│   ├── 03_explicacion_para_companeros.md  # guía didáctica para el grupo
│   └── tp4.pdf                     # consigna oficial de la cátedra
├── notebooks/
│   └── notebook.ipynb              # presentación interactiva con narrativa
├── src/                            # paquete Python con todo el código
│   ├── config.py                   # constantes (tickers, fechas, V₀, seeds)
│   ├── data.py                     # Etapa 1: descarga + caché
│   ├── regimes.py                  # Etapa 2: regímenes + Markov
│   ├── fdps.py                     # Etapa 3: ajuste t-Student
│   ├── correlation.py              # Etapa 4: covarianzas + Cholesky
│   ├── motor1.py                   # Etapa 5: generador de trayectorias
│   ├── motor2.py                   # Etapa 6: ejecutor de estrategia
│   ├── metrics.py                  # Etapa 7: VaR, Sharpe, MDD, etc.
│   ├── scenarios.py                # Etapa 8: 8 escenarios + Markowitz
│   ├── plots.py                    # Etapa 9: 6 gráficos
│   └── main.py                     # Etapa 10: orquestador end-to-end
├── data/                           # caché en disco (se genera al correr)
│   ├── prices.parquet
│   ├── returns.parquet
│   ├── regimes.parquet
│   ├── markov_matrix.npy
│   ├── fdp_params.json
│   ├── fdp_validation.parquet
│   ├── covariances.npz
│   ├── choleskys.npz
│   └── trajectories.npz            # ~260 MB, 10k trayectorias × 756 días
├── results/                        # resultados de la simulación
│   ├── scenarios_metrics.parquet   # tabla comparativa de los 8 escenarios
│   ├── scenarios_weights.json      # pesos de cada escenario
│   └── plots/
│       ├── 01_trajectories.png
│       ├── 02_vf_histograms.png
│       ├── 03_metrics_comparison.png
│       ├── 04_drawdown_evolution.png
│       ├── 05_risk_return_scatter.png
│       └── 06_returns_validation.png
└── tests/                          # tests unitarios (TBD)
```

---

## Cómo correrlo

### Requisitos

```
Python 3.10+
numpy, pandas, scipy, matplotlib, yfinance, pyarrow
jupyter (opcional, para el notebook)
```

Instalación:

```bash
pip install numpy pandas scipy matplotlib yfinance pyarrow jupyter
```

### Pipeline completo (end-to-end)

Desde la raíz del proyecto:

```bash
python3 -m src.main
```

Esto ejecuta las 9 etapas en secuencia y genera todos los archivos en `data/` y `results/`. Tiempo aproximado: **~7 segundos** si los datos están cacheados, **~25 segundos** si hay que descargar y recalcular todo.

### Etapas individuales

Cada módulo se puede correr de forma independiente para validar/depurar esa etapa:

```bash
python3 -m src.data         # descarga + retornos
python3 -m src.regimes      # regímenes + Markov
python3 -m src.fdps         # ajuste t-Student
python3 -m src.correlation  # covarianzas
python3 -m src.motor1       # genera trayectorias
python3 -m src.motor2       # tests del ejecutor
python3 -m src.metrics      # tests de métricas
python3 -m src.scenarios    # corre los 8 escenarios
python3 -m src.plots        # genera los 6 gráficos
```

### Notebook interactivo

```bash
jupyter notebook notebooks/notebook.ipynb
```

El notebook recorre el pipeline completo con narrativa pedagógica y todos los gráficos embebidos. Es la pieza recomendada para presentar.

---

## Las 9 etapas en una línea

1. **Datos** → descargar precios diarios y calcular retornos log.
2. **Regímenes** → etiquetar cada día como estable/estresado y estimar la matriz de transición Markov.
3. **FDPs** → ajustar 10 distribuciones t-Student (5 activos × 2 regímenes).
4. **Correlación** → calcular matriz de covarianza Σ por régimen y descomposición de Cholesky.
5. **Motor 1** → generar 10.000 trayectorias de precios (756 días × 5 activos) usando todos los modelos anteriores.
6. **Motor 2** → aplicar una estrategia `(W, T, S)` a cada trayectoria y calcular el valor final.
7. **Métricas** → calcular media, percentiles, Sharpe, VaR, drawdown, probabilidad de pérdida.
8. **Escenarios** → repetir Motor 2 sobre los 8 escenarios definidos.
9. **Visualizaciones** → 6 gráficos comparativos.

---

## Los 8 escenarios

| # | Estrategia | Pesos | Horizonte | Stop-loss |
|---|---|---|---|---|
| 1 | Equiponderado (control) | 20% en cada producto | 1 año | — |
| 2 | Mínima varianza (Markowitz) | calculado | 1 año | — |
| 3 | Máximo Sharpe (Markowitz) | calculado | 1 año | — |
| 4 | 100% Soja + freno 15% | 100% soja | 1 año | 15% |
| 5 | Granero (33/33/33) | 33% soja, 33% maíz, 33% trigo | 1 año | — |
| 6 | Hedge ganadero | 50% granos, 50% ganado | 1 año | — |
| 7 | Equiponderado + freno 15% | 20% en cada producto | 1 año | 15% |
| 8 | Hedge ganadero a 3 años + freno 20% | 50% granos, 50% ganado | 3 años | 20% |

---

## Hallazgos principales

1. **La diversificación importa**: estrategias concentradas (sojero, granero) tienen Sharpe cercano a cero o negativo. Las balanceadas funcionan mejor.

2. **El ganado es el mejor diversificador**: al estar descorrelacionado del resto del agro (correlación < 0.1), suaviza las caídas. Las dos estrategias ganadoras lo tienen como protagonista.

3. **El stop-loss tiene trade-off claro**: protege contra caídas grandes pero recorta upside. Útil en estrategias volátiles, no tanto en bien diversificadas.

4. **La estrategia recomendada** (criterio: máximo Sharpe con probabilidad de pérdida ≤ 40%): **#3 Máximo Sharpe** (37% aceite de soja + 63% ganado, 1 año, sin stop-loss). Sharpe = 0.49, retorno esperado +12%, MDD = -16.5%, P(pérdida) = 31.3%.

---

## Notas técnicas

### Reproducibilidad

Toda la simulación usa `np.random.default_rng(42)`. Cualquier corrida produce **exactamente los mismos resultados**. Para correr con otra semilla, modificar `SEED` en `src/config.py`.

### Caché en disco

Cada etapa cachea su salida en `data/`. La primera corrida descarga y calcula todo (~25 s); las siguientes leen del disco (~0.5 s). Para forzar recálculo: borrar el archivo correspondiente o pasar `force=True` a `load_or_compute()`.

### Common random numbers

Las 10.000 trayectorias del Motor 1 se generan **una sola vez** y se reutilizan para los 8 escenarios. Esto garantiza que las diferencias entre escenarios provienen de la estrategia, no del azar.

### Limitaciones documentadas

- El **ganado** tiene `df ≈ 2` en el ajuste t-Student (varianza teórica infinita). Aplicamos un clip de ±25% a los retornos diarios para evitar outliers absurdos.
- Los regímenes son binarios (estable/estresado).
- No modelamos costos transaccionales ni impacto de mercado.

---

## Documentación

Todos los documentos del trabajo están en `docs/`:

- **`00_propuesta_breve.md`**: propuesta para presentar el tema en clase (versión de ~1.5 páginas).
- **`00_propuesta_una_hoja.md`**: variante más compacta.
- **`01_presentacion_de_tema.md`**: versión extendida que sirve de base para el paper académico.
- **`03_explicacion_para_companeros.md`**: guía pedagógica con explicaciones accesibles para el resto del grupo.
- **`tp4.pdf`**: consigna oficial de la cátedra.

---

## Licencia / Autoría

Trabajo académico realizado para la cátedra de Simulación de UTN FRBA. Datos públicos de Yahoo Finance.
