# TP4 — Propuesta de tema (1 página)

**Materia**: Simulación · **UTN FRBA** · **Grupo N° 10**

## Título
**Simulación Monte Carlo para la optimización de un portafolio del complejo agroexportador argentino**

## Enunciado del problema

Un **ALyC** local desea ofrecer a sus clientes un portafolio profesional de exposición al complejo agroexportador argentino (granos + ganado), como alternativa de inversión diversificada. El producto debe optimizar el balance entre retorno esperado y riesgo ante eventos como sequías o shocks geopolíticos, ya que será comercializado a inversores minoristas e institucionales.

Para diseñar este producto, el ALyC debe definir **3 variables operativas** sobre las cuales optimizar:

- **`W`** — **composición del portafolio**: qué porcentaje del capital invertir en cada commodity (soja, maíz, trigo, aceite de soja, ganado).
- **`T`** — **horizonte de inversión**: por cuánto tiempo mantener la posición antes de liquidar (1, 2 o 3 años).
- **`S`** — **umbral de stop-loss**: a qué nivel de pérdida sobre el capital inicial liquidar automáticamente para limitar caídas catastróficas.

**Pregunta**: ¿cuál es la combinación óptima de `(W, T, S)` que el ALyC debería ofrecer a sus clientes para maximizar el retorno esperado controlando el riesgo de pérdida ante eventos extremos?

## Variables

| Tipo | Variables |
|---|---|
| **Datos** | `R_i`, `Σ`, `P_trans` |
| **Control** | `W`, `T`, `S` — **3 variables** |
| **Resultado** | `VF`, `SR`, `MDD`, `VaR_95`, `PP` |
| **Estado** | `V_t`, `DD_t`, `Régimen_t`, `Stop_t` |

**Significado de cada sigla**:

- `R_i` — las 10 fórmulas estadísticas que describen cómo se comportan los retornos diarios de cada producto, una por commodity y por régimen de mercado (estable/estresado).
- `Σ` — tabla 5×5 que indica cuán correlacionados se mueven entre sí los 5 productos.
- `P_trans` — probabilidades de que el mercado pase de un estado a otro entre días (estable → estresado, etc.).
- `W` — porcentaje del capital invertido en cada producto (debe sumar 100%).
- `T` — cantidad de días que dura la inversión antes de liquidarla.
- `S` — porcentaje de pérdida máxima permitida; al alcanzarse se vende todo automáticamente.
- `VF` — **Valor Final** del portafolio al cierre (cuánta plata terminás teniendo).
- `SR` — **Sharpe Ratio**: retorno ganado por unidad de riesgo (más alto = mejor).
- `MDD` — **Máximo Drawdown**: la peor caída desde un pico hasta un valle dentro del recorrido.
- `VaR_95` — **Value at Risk al 95%**: la pérdida que no se supera en el 95% de los casos simulados.
- `PP` — **Probabilidad de Pérdida**: porcentaje de simulaciones que terminan con menos plata de la inicial.
- `V_t` — valor actual del portafolio en el día `t` durante la simulación.
- `DD_t` — caída actual respecto al máximo histórico hasta el día `t`.
- `Régimen_t` — estado del mercado en el día `t`: estable o estresado.
- `Stop_t` — bandera que indica si el stop-loss ya se activó en ese camino (0 = no, 1 = sí).

## TEI

En cada tick diario se ejecutan rutinariamente: sorteo del régimen vía `P_trans`, sampleo de retornos t-Student, y actualización de precios y `V_t`. El tick auto-genera el próximo tick mientras la simulación no termine; sobre eso operan los eventos condicionales:

| Evento | EFNC | EFC | Condición |
|---|---|---|---|
| Tick diario | Tick diario (`t+1`) | Activación de stop-loss | `V_t < V₀(1−S)` y `Stop_t=0` |
| Tick diario | Tick diario (`t+1`) | Rebalanceo a `W` | `t mod 21 == 0` |
| Tick diario | — (sin próximo tick) | Fin de simulación | `t ≥ T` o `Stop_t=1` |

## TEF

`TPT` (próximo tick), `TPR` (próximo rebalanceo), `TPF` (fin de simulación, `T`).

## Escenarios

| # | `W` | `T` | `S` |
|---|---|---|---|
| 1 | Equiponderado (0.2 cada uno) | 1 año | — |
| 2 | Mínima varianza | 1 año | — |
| 3 | Máximo Sharpe | 1 año | — |
| 4 | 100% Soja | 1 año | 15% |
| 5 | 33% Soja / 33% Maíz / 33% Trigo | 1 año | — |
| 6 | 50% Granos / 50% Ganado | 1 año | — |
| 7 | Equiponderado | 1 año | 15% |
| 8 | 50% Granos / 50% Ganado | 3 años | 20% |

## Resultados esperados

Por escenario: distribución de `VF`, métricas (media, P5, P95, Sharpe, MDD, VaR, ES, P(pérdida)), gráficos comparativos. **Salida**: recomendación cuantitativa de `(W*, T*, S*)`.

**Qué significa cada salida**:

- **Distribución de `VF`** — histograma con los 10.000 valores finales del portafolio (uno por camino simulado). Muestra cómo se reparten los posibles resultados: si están concentrados (estrategia consistente) o dispersos (estrategia volátil).
- **Media** — promedio de los 10.000 valores finales. Indica cuánto se gana o pierde "en promedio" con esa estrategia.
- **P5** (percentil 5) — el 5% de los caminos terminó por debajo de este valor. Es el "escenario malo": en el 5% de los futuros peores, no recuperás más que esto.
- **P95** (percentil 95) — el 95% de los caminos terminó por debajo de este valor. Es el "escenario bueno": solo el 5% de los futuros mejores supera este número.
- **Sharpe** — retorno por unidad de riesgo asumido. Mayor = mejor relación entre ganancia y volatilidad aguantada.
- **MDD** (Máximo Drawdown) — la peor caída desde un pico anterior dentro del recorrido. Mide qué tan fea fue la peor parte del camino, aunque al final hayas recuperado.
- **VaR** (Value at Risk al 95%) — la pérdida que no se supera en el 95% de los casos. Estándar regulatorio para cuantificar el riesgo de pérdida.
- **ES** (Expected Shortfall al 95%) — promedio de las pérdidas en el 5% peor de los casos. Te dice qué tan grave es lo malo cuando lo malo realmente pasa (complementa al VaR).
- **P(pérdida)** — porcentaje de los 10.000 caminos que terminaron con menos plata de la que se invirtió.
- **Gráficos comparativos** — abanico de trayectorias (visualización de la dispersión), histogramas superpuestos de `VF` por escenario, evolución del drawdown promedio.
- **Recomendación final `(W*, T*, S*)`** — la combinación de pesos, horizonte y stop-loss que mejor balancea retorno y riesgo según un criterio explícito (ej: máximo Sharpe con probabilidad de pérdida menor al 20%).
