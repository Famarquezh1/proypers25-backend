# Prueba técnica del 31 de diciembre de 2026

La primera captura produjo 2.396 eventos y 71 lanzamientos. La siguiente fue independiente y parcialmente simultánea. No sumar sus resultados.

En la segunda captura hubo 151,15 segundos entre el primer evento y el último. Se guardaron 10.086 pares únicos de firma e índice de log, con 186 lanzamientos, 5.142 compras y 4.758 ventas observadas. Pasaron los filtros 15 lanzamientos. Se ejecutaron seis pruebas unitarias con éxito.

Simulación con USD 200 por estrategia, escenario fijo de 100 USD por SOL y semilla 25.

| Estrategia | Entradas | Ventas simuladas | Salidas sin recuperación estimada | Abiertas | Entradas omitidas |
|---|---:|---:|---:|---:|---:|
| Volumen y precio | 9 | 1 | 3 | 5 | 1 |
| Historial | 0 | 0 | 0 | 0 | 0 |
| Combinada | 0 | 0 | 0 | 0 | 0 |
| Azar | 7 | 1 | 3 | 3 | 1 |

La falta de recuperación refleja el supuesto conservador del simulador, sin demostrar que una venta real hubiera fallado. Historial y combinada no generaron señales. Esta ventana sirve para validar el procesamiento. No permite estimar una ventaja. Las bases temporales locales no se incluyen en Git.
