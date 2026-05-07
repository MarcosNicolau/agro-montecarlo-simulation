# TP4 — Propuesta de tema (1 página)

**Materia**: Simulación · **UTN FRBA** · **Grupo N° 10**

## Título
**Simulación Monte Carlo para la optimización de un portafolio del complejo agroexportador argentino**

## Enunciado del problema

Un **ALyC** local desea ofrecer a sus clientes un portafolio profesional de exposición al complejo agroexportador argentino (granos + ganado), como alternativa de inversión diversificada. El producto debe optimizar el balance entre retorno esperado y riesgo ante eventos como sequías o shocks geopolíticos, ya que será comercializado a inversores minoristas e institucionales.

Para diseñar este producto, el ALyC debe definir **4 variables operativas** sobre las cuales optimizar:

- **`WE(i)`** — **composición del portafolio**: qué porcentaje del capital invertir en cada commodity (soja, maíz, trigo, aceite de soja, ganado). Los pesos deben sumar 1.
- **`TF`** — **horizonte de inversión**: por cuánto tiempo mantener la posición antes de liquidar (1, 2 o 3 años).
- **`S`** — **umbral de stop-loss**: a qué nivel de pérdida sobre el capital inicial liquidar automáticamente para limitar caídas catastróficas.
- **`VI`** — **valor inicial invertido**: capital al inicio (USD 100.000).

**Pregunta**: ¿cuál es la combinación óptima de `(WE, TF, S)` que el ALyC debería ofrecer a sus clientes para maximizar el retorno esperado controlando el riesgo de pérdida ante eventos extremos?

## Variables

| Tipo | Variables |
|---|---|
| **Datos** | `R(i)`, `RE(i)` |
| **Control** | `WE(i)`, `TF`, `S`, `VI` |
| **Estado** | `W_t(i)`, `V_t(i)`, `Stop_t` |
| **Resultado** | `PVF`, `P5`, `P95`, `P_loss`, `VaR_95`, `MDD_mean`, `Stop_rate`, `Sharpe_ratio` |

**Significado de cada sigla**:

- `R(i)` — distribución t-Student del retorno diario por producto en régimen estable.
- `RE(i)` — distribución t-Student del retorno diario por producto en régimen estresado.
- `WE(i)` — porcentaje del capital invertido en cada producto (debe sumar 1).
- `TF` — duración de la inversión, en días bursátiles.
- `S` — umbral de stop-loss (% de pérdida sobre `VI` que dispara la liquidación automática).
- `VI` — capital invertido al inicio (USD 100.000).
- `W_t(i)` — peso actual de cada activo en el día `t` (cambia con los precios y rebalanceos).
- `V_t(i)` — valor invertido en cada activo en el día `t`.
- `Stop_t` — bandera que indica si el stop-loss ya se activó en ese camino.
- `PVF` — **Promedio del Valor Final**: promedio de los 10.000 valores finales.
- `P5`, `P95` — percentiles 5 y 95 de los valores finales (escenarios malo y bueno).
- `P_loss` — **Probabilidad de Pérdida**: porcentaje de simulaciones que terminan con menos plata de la inicial.
- `VaR_95` — **Value at Risk al 95%**: la pérdida que no se supera en el 95% de los casos simulados.
- `MDD_mean` — **Máximo Drawdown promedio**: peor caída desde un pico anterior, promediada sobre los 10.000 caminos.
- `Stop_rate` — porcentaje de caminos donde se activó el stop-loss.
- `Sharpe_ratio` — retorno por unidad de riesgo (volatilidad anualizada). Más alto = mejor.

## TEI

En cada tick diario se ejecutan rutinariamente: sorteo del régimen, sampleo de retornos t-Student, y actualización de precios y `V_t(i)`. El tick auto-genera el próximo tick mientras la simulación no termine; sobre eso operan los eventos condicionales:

| Evento | EFNC | EFC | Condición |
|---|---|---|---|
| Tick diario | Tick diario (`t+1`) | Activación de stop-loss | `V_total < VI · (1 − S)` y `Stop_t = 0` |
| Tick diario | Tick diario (`t+1`) | Rebalanceo a `WE` | `t mod 21 == 0` |
| Tick diario | — (sin próximo tick) | Fin de simulación | `t ≥ TF` o `Stop_t = 1` |

## TEF

`TPT` (próximo tick), `TPR` (próximo rebalanceo), `TPF` (fin de simulación, `TF`).

## Escenarios

| # | `WE` | `TF` | `S` |
|---|---|---|---|
| 1 | Equiponderado (0.2 cada uno) | 1 año | — |
| 2 | Mínima varianza (Markowitz) | 1 año | — |
| 3 | Máximo Sharpe (Markowitz) | 1 año | — |
| 4 | 100% Soja | 1 año | 15% |
| 5 | 33% Soja / 33% Maíz / 33% Trigo | 1 año | — |
| 6 | 50% Granos / 50% Ganado | 1 año | — |
| 7 | Equiponderado | 1 año | 15% |
| 8 | 50% Granos / 50% Ganado | 3 años | 20% |

## Resultados esperados

Por escenario: distribución de los valores finales `VF`, métricas (`PVF`, `P5`, `P95`, `Sharpe_ratio`, `MDD_mean`, `VaR_95`, `P_loss`, `Stop_rate`), gráficos comparativos. **Salida**: recomendación cuantitativa de `(WE*, TF*, S*)`.

**Qué significa cada salida**:

- **Distribución de `VF`** — histograma con los 10.000 valores finales del portafolio (uno por camino simulado). Muestra cómo se reparten los posibles resultados: si están concentrados (estrategia consistente) o dispersos (estrategia volátil).
- **`PVF`** — promedio de los 10.000 valores finales. Indica cuánto se gana o pierde "en promedio" con esa estrategia.
- **`P5`** (percentil 5) — el 5% de los caminos terminó por debajo de este valor. Es el "escenario malo".
- **`P95`** (percentil 95) — el 95% de los caminos terminó por debajo de este valor. Es el "escenario bueno".
- **`Sharpe_ratio`** — retorno por unidad de riesgo asumido. Mayor = mejor relación entre ganancia y volatilidad aguantada.
- **`MDD_mean`** — la peor caída desde un pico anterior dentro del recorrido, promediada sobre los 10.000 caminos.
- **`VaR_95`** — la pérdida que no se supera en el 95% de los casos. Estándar regulatorio.
- **`P_loss`** — porcentaje de los 10.000 caminos que terminaron con menos plata de la que se invirtió.
- **`Stop_rate`** — porcentaje de caminos donde se activó el stop-loss.
- **Gráficos comparativos** — abanico de trayectorias, histogramas superpuestos de `VF` por escenario, evolución del drawdown promedio.
- **Recomendación final `(WE*, TF*, S*)`** — la combinación de pesos, horizonte y stop-loss que mejor balancea retorno y riesgo según un criterio explícito (ej: máximo Sharpe con `P_loss ≤ 40%`).
