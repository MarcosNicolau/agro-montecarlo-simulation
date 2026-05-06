# Speech de la presentación: TP4 Simulación

División en **3 oradores** para 10 minutos. Cada bloque está pensado para que el cierre de un orador conecte naturalmente con el inicio del siguiente.

**Tiempos sugeridos**:
- Orador 1: ~3 min (slides 1-4)
- Orador 2: ~3:45 min (slides 5-8)
- Orador 3: ~3:15 min (slides 9-12)
- Total: ~10 min

**Tip**: leer el speech en voz alta antes de la presentación para encontrar el ritmo personal y ajustar palabras donde sea necesario.

---

## ORADOR 1: Introducción y planteamiento

### Slide 1: Portada (~15s)

> "Buenos días. Vamos a presentar nuestro trabajo donde aplicamos **simulación Monte Carlo** a un caso de inversión sobre el complejo agroexportador argentino. La idea fue construir un modelo del comportamiento histórico de los precios, generar miles de futuros posibles, y evaluar distintas estrategias de inversión sobre esos futuros para recomendar la mejor."

### Slide 2: El problema (~60s)

> "El planteo es el siguiente: una **sociedad de bolsa local**, conocida como **ALyC**, quiere ofrecer a sus clientes un producto de inversión que les dé exposición al **complejo agroexportador argentino**. Eligió cinco commodities representativos: soja, maíz, trigo, aceite de soja y ganado en pie."
>
> "Para diseñar el producto, la sociedad de bolsa tiene que tomar **cuatro decisiones**:"
>
> - "**WE(i)**, cómo repartir el capital entre los cinco activos, los pesos esperados de cada uno, que deben sumar 1."
> - "**TF**, por cuánto tiempo dejar la inversión: 1, 2 o 3 años."
> - "**S**, un freno automático que vende todo si el portafolio cae más allá de un cierto porcentaje del capital inicial."
> - "**VI**, el valor inicial invertido, fijado en 100.000 dólares."
>
> "Y la pregunta del trabajo es: **¿cuál combinación de estos parámetros es la mejor?**"

### Slide 3: ¿Por qué simulación? (~60s)

> "Esta pregunta no se puede responder de forma analítica. El comportamiento del mercado es complejo, los activos no se mueven independientemente, y la regla del stop-loss depende del camino que toma cada trayectoria."
>
> "Por eso usamos **simulación Monte Carlo**. La idea es:"
>
> - "Aprender los patrones del histórico, con más de 12 años de datos."
> - "Inventar **10.000 futuros posibles** que sean coherentes con esos patrones."
> - "Probar cada estrategia sobre cada futuro y ver cómo termina."
> - "Comparar resultados y elegir la mejor."
>
> "En palabras simples: cuando no se puede calcular algo de forma exacta, se generan muchas muestras aleatorias y se trabaja sobre los resultados promedio."

### Slide 4: Datos (~45s)

> "Los datos que usamos son los **precios diarios de cierre** de los cinco commodities, descargados de Yahoo Finance, durante el período 2014 a 2026."
>
> "Pero los precios no son lo que modelamos directamente. Trabajamos con los **retornos logarítmicos diarios**, cuánto cambió el precio de un día al otro, en porcentaje."
>
> "¿Por qué retornos en lugar de precios? Porque los precios cambian de escala con el tiempo: la soja en 2014 valía 1.300, en 2026 vale 1.200. No se puede modelar con una sola fórmula. En cambio, los retornos diarios oscilan en un rango estable y son comparables a lo largo de toda la serie."

> **Transición al orador 2**: "Sobre estos retornos construimos el modelo del mercado. **[Nombre del orador 2]** va a explicar cómo."

---

## ORADOR 2: Modelo y simulación

### Slide 5: Modelo del mercado (~90s)

> "Gracias. El modelo del mercado tiene **cuatro componentes**, cada uno capturando un aspecto distinto del comportamiento histórico."
>
> "**Primero, regímenes de mercado.** El mercado no se comporta igual todo el tiempo: hay períodos tranquilos y períodos de crisis. Etiquetamos cada día como **estable** o **estresado** según la volatilidad reciente. En el histórico, alrededor del 75% de los días son estables y 25% estresados. Detectamos correctamente las crisis reales: 2022 con la guerra de Ucrania y la sequía argentina, 2021 post-COVID."
>
> "**Segundo, una cadena de Markov de dos estados** modela las transiciones entre regímenes. Como ven en la matriz, las probabilidades en la diagonal son altas: si hoy es estable, hay 98% de chance de seguir estable mañana; si hoy es estresado, 95% de seguir en crisis. Esto produce **rachas realistas**, las crisis duran semanas o meses, no días sueltos."
>
> "**Tercero, distribuciones t-Student**, una por cada combinación de activo y régimen, totalizando diez. Las elegimos porque capturan mejor que la normal los **eventos extremos** que se observan en commodities."
>
> "**Cuarto, una estructura de correlación** entre activos. Esto nos da un hallazgo importante: los **granos están correlacionados** entre sí, pero el **ganado se mueve casi independientemente** del resto. Veremos enseguida que esta independencia del ganado es clave."

### Slide 6: Motor 1 (~60s)

> "Con esos modelos ajustados, el **Motor 1** genera las trayectorias futuras. Para cada uno de los 10.000 caminos y cada uno de los 756 días simulados, en cada día hace tres cosas:"
>
> - "Sortea el régimen del día siguiendo la cadena de Markov."
> - "Muestrea cinco retornos de las distribuciones t-Student del régimen activo y los ajusta para que respeten la correlación histórica entre activos."
> - "Actualiza los precios con la fórmula recursiva, que garantiza que los precios siempre sean positivos."
>
> "Algo importante: las **10.000 trayectorias se generan una sola vez** y se reutilizan para los ocho escenarios. Esto se llama *common random numbers* y garantiza que las diferencias entre escenarios vienen de la **estrategia**, no del azar."

### Slide 7: Validación (~30s)

> "Antes de usar el modelo para decisiones, lo validamos. Como ven en los histogramas, los retornos simulados, en rojo, se superponen casi perfectamente con los históricos, en azul, en los cinco activos. Además, la proporción de días estresados simulada es 24.9%, prácticamente igual a la histórica de 25%, y las matrices de correlación se desvían menos de 0.03 en valor absoluto."

### Slide 8: Motor 2 (~60s)

> "Una vez generadas las trayectorias, el **Motor 2** aplica una estrategia específica sobre cada una. La estrategia se define con los parámetros del problema: pesos esperados WE, duración TF y stop-loss S, sobre un valor inicial VI de 100.000 dólares."
>
> "Para cada trayectoria, día por día:"
>
> - "Aplica el retorno a cada activo y suma para obtener el valor total del portafolio en el día t."
> - "Verifica el stop-loss: si el portafolio cae por debajo de VI por (1 menos S), vende todo y se queda en cash hasta el final."
> - "Cada 21 días rebalancea, redistribuyendo para volver a los pesos esperados WE."
>
> "Al cabo de TF días, registra el **valor final VF**. Como hacemos esto sobre 10.000 trayectorias, terminamos con 10.000 valores finales por estrategia, que definen su **distribución de resultados posibles**."

> **Transición al orador 3**: "Con esto pasamos a evaluar las ocho estrategias y mostrar los resultados. **[Nombre del orador 3]** va a llevar esa parte."

---

## ORADOR 3: Resultados y conclusiones

### Slide 9: Los 8 escenarios (~30s)

> "Gracias. Diseñamos **ocho estrategias** que representan distintas filosofías de inversión: el equiponderado como control, las dos que da el método clásico de Markowitz, mínima varianza y máximo Sharpe, una apuesta concentrada al 100% en soja, una solo de granos, una mitad granos y mitad ganado, una equiponderada con stop-loss, y una variante a tres años."

### Slide 10: Resultados (~90s)

> "Los resultados muestran patrones claros."
>
> "Las estrategias **concentradas son las peores**. El escenario 4, todo en soja, y el escenario 5, solo granos, tienen Sharpe cercano a cero o negativo y la mayor probabilidad de pérdida, casi 50%."
>
> "Las estrategias **con ganado son las mejores**. El escenario 3, máximo Sharpe de Markowitz, lidera con Sharpe 0.49 y un retorno esperado del 12%. El escenario 2, mínima varianza, y el escenario 6, hedge ganadero, le siguen de cerca."
>
> "El gráfico de la derecha es la **frontera empírica de riesgo y retorno**. Cada punto es una estrategia. Las que están **arriba a la izquierda**, alto retorno, bajo riesgo, son las mejores. Vemos al escenario 3 arriba y a las concentradas abajo a la derecha."

### Slide 11: Recomendación (~45s)

> "Aplicando un **criterio explícito**, maximizar el Sharpe ratio sujeto a que la probabilidad de pérdida no supere el 40%, lo cual es un umbral aceptable para un producto destinado a clientes minoristas, el ganador es el **Escenario 3, Máximo Sharpe**."
>
> "La composición es 37% en aceite de soja y 63% en ganado, con horizonte de un año y sin stop-loss. Las métricas son: capital esperado de USD 111.998 sobre 100.000 iniciales, eso es +12%; Sharpe ratio de 0.49; máximo drawdown promedio de -16.5%; y probabilidad de pérdida del 31%."
>
> "Como alternativa cercana mencionamos el escenario 6, hedge ganadero, con menor drawdown y composición más diversificada."

### Slide 12: Conclusiones (~60s)

> "Para cerrar, respondemos la pregunta del problema con números concretos."
>
> "**La estrategia recomendada** es el escenario 3: 37% aceite de soja y 63% ganado, un año, sin stop-loss. Retorno esperado del 12%, Sharpe 0.49, probabilidad de pérdida 31%."
>
> "Si el cliente tiene **otra prioridad**, hay alternativas:"
>
> - "Si quiere **mayor retorno absoluto**, el escenario 8 a tres años da +25%, pero con un drawdown del 21%."
> - "Si prioriza **menor drawdown**, el escenario 6, hedge ganadero 50/50, tiene la mejor estabilidad y composición más diversificada."
> - "Las **peores opciones** son las concentradas: 100% soja o solo granos, con Sharpe cercano a cero y probabilidad de pérdida del 50%."
>
> "Del **modelo de simulación** aprendimos tres cosas: el ganado es el diversificador clave por su descorrelación natural con los granos, mantenida incluso en crisis. El stop-loss tiene un trade-off claro: protege la cola izquierda pero recorta el upside. Y la metodología es reutilizable, cambiar parámetros, escenarios o el universo de activos es directo."
>
> "Muchas gracias, abrimos a preguntas."

---
