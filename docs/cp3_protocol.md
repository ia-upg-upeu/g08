# CP3: comparación de Qwen con y sin recuperación

## Alcance aprobado y trazabilidad

El 20/12/2026 la estudiante confirmó que el profesor aprobó Qwen con RAG para el grupo. Esta confirmación procede de la estudiante; no se adjunta una resolución escrita. La mejora consiste en proporcionar fuentes al modelo preentrenado, sin actualizar sus parámetros. No se ha ejecutado LoRA ni QLoRA.

La clasificación WDBC del CP2 se conserva: partición estratificada 341/114/114, semilla 2026, imputación por mediana, escalado y regresión logística C=1. Los datos de prueba se usaron previamente durante el curso; esta reproducción no constituye validación externa ni un nuevo conjunto oculto.

El CP2 tenía un recuperador y tres consultas de comprobación, pero no respuestas medidas de Qwen. Por ello, en CP3 se mide por primera vez una ablación pareada de la capa generativa. No se comparan sus métricas textuales con el AUC del clasificador ni se atribuyen respuestas nuevas al CP2.

## Diseño fijado antes de ejecutar

- Modelo: Qwen2.5-1.5B-Instruct, GGUF oficial Q4_K_M; revisión y ejecución en `configs/qwen_rag.json`.
- 30 preguntas sintéticas nuevas: 10 sobre datos, 10 sobre interpretación y límites, 10 fuera de la información del corpus.
- Corpus operativo: los mismos tres documentos breves del CP2. No son datos de entrenamiento del clasificador ni del LLM.
- Condiciones: Qwen sin recuperación y el mismo Qwen con el recuperador del CP2, k=1. No se ajusta el recuperador usando las preguntas.
- Mismas instrucciones, cuantización, semilla 2026, temperatura 0 y máximo de 144 tokens de salida. Orden de las 60 ejecuciones aleatorizado una vez con semilla 2026.
- El prompt exige basarse en el contexto. Sin recuperación, la abstención es una consecuencia esperable del diseño, no prueba de que Qwen desconozca los hechos.
- Los archivos de entrada y sus SHA-256 quedan registrados antes de generar la primera respuesta en `eval/qwen_manifest.json`. El programa comprueba compatibilidad antes de reanudar.

## Evidencia y evaluación

`eval/qwen_answers.jsonl` conserva pregunta, condición, contexto recuperado, respuesta íntegra, motivo de finalización, tokens y tiempo medido. Un fallo de ejecución no se sustituye por una respuesta inventada. Las salidas cortadas por longitud se conservan y cuentan como tales.

`eval/qwen_metrics.json` informa únicamente medidas mecánicas: número de respuestas con cita, identificadores de cita desconocidos, cortes por longitud y tiempo medio. Una cita existente no garantiza que sustente la afirmación. Estas cifras no deben llamarse exactitud factual ni calidad de la explicación.

El artículo del grupo proponía dos evaluadores humanos, revisión ciega y arbitraje. Esa fase permanece pendiente hasta que personas reales completen la rúbrica. `eval/human_review.csv` contiene las respuestas con casillas vacías; no se atribuyen evaluaciones al docente ni a integrantes del grupo. El análisis cualitativo asistido por IA, si se incorpora, se identifica por separado.

## Límites de la comparación

El corpus de tres fragmentos y las preguntas redactadas para este ensayo son pequeños y artificiales. No representan consultas reales ni prueban generalización. No hubo selección de hiperparámetros sobre estas preguntas; tampoco una validación previa del generador. El ensayo es exploratorio y debe repetirse con preguntas independientes antes de adoptar configuraciones. La semilla no garantiza igualdad bit a bit en otro equipo o versión.

Se usa CPU local, sin API de pago ni AWS. La latencia depende de la carga de la computadora y no se interpreta como benchmark de rendimiento. La cuantización puede cambiar el comportamiento respecto de los pesos originales; ambas condiciones usan la misma versión cuantizada. El clasificador y el generador tienen fines académicos y no se usan para diagnóstico o decisiones sobre pacientes.

## Relación con los artículos

Lewis y colaboradores (2020), https://arxiv.org/abs/2005.11401, proponen recuperación y generación entrenadas con DPR/BART. Este trabajo adapta la idea de suministrar evidencia, usando recuperación léxica y Qwen congelado; no replica el entrenamiento ni sus resultados. El informe de Qwen2.5, https://arxiv.org/abs/2412.15115, describe la familia del generador, no valida este prototipo. El análisis clásico WDBC ya se documentó en `docs/base-paper-report.pdf`.

## Próximo paso CP4

Incorporar una interfaz reproducible con el clasificador fijo, fuentes visibles y límites de uso; completar la evaluación humana con preguntas independientes y una validación de uso real. No declarar satisfacción de usuarios ni despliegue funcional hasta haberlos comprobado.
