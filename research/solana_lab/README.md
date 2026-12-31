# ProyPers25 · laboratorio de Solana

Prototipo de captura y simulación por lotes en Python 3.12. Solo lectura. Sin credenciales, firmas, billetera propia ni órdenes reales. La ejecución termina al agotarse el plazo. Sin despliegue continuo.

## Prueba independiente

Desde esta carpeta, en un entorno separado, usar una base nueva para cada muestra independiente.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python radar.py --seconds 600 --db muestra.sqlite
.venv/bin/python paper.py muestra.sqlite --usd 100 --seed 25 > informe.json
```

100 USD por SOL es un escenario fijo para probar el programa. Sustituir por una hipótesis documentada antes de la prueba. No equivale a cotización en vivo. La salida incluye decisiones, horas de recepción, firmas de referencia y saldos. Las cantidades de tokens están en unidades mínimas y las direcciones en hexadecimal.

## Reglas exploratorias

- Se escuchan logs confirmados del [programa Pump](https://github.com/pump-fun/pump-public-docs/blob/main/idl/pump.json) en la red principal. Se omiten transacciones fallidas y se evita duplicar firma e índice de log. Solo se evalúan lanzamientos observados y eventos compatibles con reservas SOL positivas.
- Durante 10 segundos se mide concentración. Se exigen al menos tres compradores, máximo 60% por comprador y 30% para el creador, y reservas reales de al menos 0,5 SOL con tokens disponibles. La primera operación posterior debe llegar antes de superar 15 segundos.
- Volumen exige compras netas de al menos 1 SOL y alza de precio. Historial exige dos compradores distintos del creador con al menos tres antecedentes medidos y dos tercios favorables. Un antecedente favorable es una subida de 20% desde la primera observación hasta una operación entre 70 y 80 segundos. Solo se usan antecedentes ya observados. Esta medida ignora antecedentes sin cotización final y puede sesgar la selección. Combinada exige ambas señales. Control selecciona con probabilidad de 50% por semilla, sin igualar cantidad de operaciones.
- Cada cuenta comienza con USD 200 simulados. Entrada de USD 10 entre 2 y 7 segundos tras la señal. Salida entre 60 y 70 segundos tras la entrada. Se estima impacto mediante producto constante con reservas virtuales y se compara con reservas reales. Se descuentan 2,5% y USD 0,05 por lado como supuestos. Una salida sin precio o liquidez en plazo recupera cero por prudencia. Una posición aún abierta al terminar la muestra no cuenta como pérdida cerrada. El efectivo libre por sí solo no mide rendimiento.

## Límites y cierre

Los cortes de conexión aparecen como Stream gap y no se reconstruyen. Descartar ventanas con huecos para evaluar rendimiento. No hay seguimiento de migraciones, vínculos de financiación ni garantía de ejecución. Las pruebas sintéticas verifican lógica, no rentabilidad. El historial se forma dentro de cada captura. Las ejecuciones independientes reinician el capital.

Antes de una validación sostenida faltan almacenamiento con rotación, supervisión, control aleatorio comparable por exposición y múltiples semillas, validación de cotizaciones y análisis de financiación. Congelar reglas y separar datos futuros. Máximo de dos semanas de desarrollo y 30 días de prueba. Si faltan observaciones o no hay ventaja neta consistente frente al azar, cerrar sin pasar a dinero real.
