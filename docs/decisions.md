# Decisiones de la entrega CP3

| Decisión | Razón | Evidencia / límite |
|---|---|---|
| Conservar el clasificador CP2 | Separar la explicación del cálculo de la predicción | Se reproducen las matrices de validación y prueba; no se promete mejorar AUC con RAG. |
| Usar Qwen con RAG | Mejora confirmada como aprobada por la estudiante el 20/12/2026 | Sin actualización de parámetros; confirmación escrita del profesor no adjunta. |
| Ejecutar Qwen1.5B local cuantizado | Permite un ensayo sin contratar API ni GPU | Q4_K_M oficial; límites iguales en ambas condiciones; no equivale a ejecutar pesos originales en BF16. |
| Mantener corpus y recuperador de CP2 | Aislar la aportación de recuperar contexto | Solo tres documentos; no llamarlos base de conocimiento clínica. |
| Congelar 30 preguntas antes de generar | Evitar reescribir preguntas tras ver las respuestas | Orden y hashes en el manifiesto; conjunto sintético, no validación externa. |
| No elegir un ganador por presencia de citas | Citar no prueba fidelidad | Métricas automáticas separadas de rúbrica humana pendiente. |
| No rellenar contribuciones de otros integrantes | Mantener autoría verificable | Los integrantes revisarán y realizarán sus propios commits. |
| Solicitar revisión mediante PR | El repositorio del curso exige aprobación del profesor | No fusionar automáticamente ni crear etiqueta de entrega aceptada. |

Se adopta del artículo de RAG la necesidad de evidencia recuperada y comparación de condiciones. Se adapta su método a un corpus mínimo y un generador congelado. No se reproducen DPR/BART, el entrenamiento conjunto, la escala del índice ni las cifras de sus benchmarks. Se heredan los riesgos de fuentes incompletas y respuestas que citan sin estar sustentadas.
