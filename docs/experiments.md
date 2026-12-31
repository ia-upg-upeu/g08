# Registro de experimentos

## E01 - CP2 reproducido

Ejecución UTC: 2026-12-21T03:59:57.359056+00:00. Python 3.12.16; scikit-learn 1.7.2. Semilla 2026; regresión logística C=1, max_iter=5000; imputación por mediana y escalado entrenados solamente sobre 341 filas. Validación y prueba: 114 filas cada una, disjuntas. Validación: exactitud 0.947368, balanceada 0.934818, AUC 0.981985. Prueba: exactitud 0.973684, balanceada 0.969246, AUC 0.997024. Matriz [[71,1],[2,40]]. Coincide con CP2. Es una reproducción, no mejora nueva ni validación clínica.

## E02 - Ablación pareada de Qwen/RAG

60 respuestas ejecutadas, 30 preguntas por condición. Modelo, revisión, cuantización y parámetros en configs/qwen_rag.json. Corpus y recuperador del CP2 sin cambios. Las preguntas quedaron fijadas antes de la primera respuesta; no hubo búsqueda de hiperparámetros. Mismo prompt de sistema, temperatura 0, semilla 2026 y máximo de 144 tokens; CPU local. Entrenamiento del LLM: ninguno. Costo contratado de API/GPU/AWS: ninguno.

| Medida | Sin recuperación | Con RAG | Cambio absoluto |
|---|---:|---:|---:|
| Respuestas con cita (n=30) | 0 | 1 | +1.00 |
| Abstención detectable fuera del corpus (n=10) | 10 | 9 | -1.00 |
| Respuestas truncadas (n=30) | 0 | 0 | +0.00 |
| Tiempo medio por respuesta (s) | 14.96 | 19.93 | +4.97 |

Son indicadores mecánicos, no puntuaciones de veracidad. Una cita existente puede ser incorrecta y una abstención se detecta por expresiones, no por un juez. La comparación es exploratoria con preguntas sintéticas. No se interpreta una diferencia pequeña como ganancia general ni se extrapola a usuarios reales. Los tiempos dependen de la carga local y no prueban velocidad universal. La memoria de E02 no se registró entonces. E03 añade una medición posterior separada, con alcance y limitaciones explícitos.

El recuperador encuentra la fuente esperada en 19/20 preguntas con fuente de referencia. Este resultado solo evalúa recuperación dentro del corpus de tres documentos. La comprobación anterior de CP2 3/3 usaba otras tres consultas conocidas y no es comparable con este conjunto nuevo.

Dos correcciones: I06 e I08. Dos fallos persistentes: D03 y D10. Regresión: O09 inventa 56 ejemplos con RAG. Detalles y respuestas en docs/cp3_error_analysis.md. Revisión cualitativa asistida por IA; revisión humana doble pendiente. No se afirma cumplimiento de esa fase del protocolo del artículo.

Artefactos: eval/qwen_manifest.json, qwen_answers.jsonl, qwen_metrics.json, paired_comparison.csv, human_review.csv, baseline_metrics.json, baseline_predictions.csv y los gráficos PNG. No se retocaron respuestas para mejorar los resultados.
