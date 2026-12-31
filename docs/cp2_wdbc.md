# Grupo 08 — Clasificación WDBC y explicaciones con recuperación de fuentes

**Integrantes**  Medalit Nieves Salcedo Rodriguez, Max Alejandro Huaranja Montaño y Miguel Alexander Alviry Zapata.

## Datos y línea base

Se usa Breast Cancer Wisconsin (Diagnostic) con 569 muestras, 30 predictores numéricos y dos clases. El código descarga el conjunto mediante la copia de scikit-learn. La fuente original es UCI y su licencia es CC BY 4.0. La partición estratificada usa semilla 2026 y reserva 341 casos para entrenamiento, 114 para validación y 114 para prueba. La imputación por mediana y la estandarización se ajustan con los casos de entrenamiento. El proyecto usa la predicción con fines educativos.

| Partición | n | Exactitud | Exactitud balanceada | ROC-AUC |
|---|---:|---:|---:|---:|
| Validación | 114 | 0.9474 | 0.9348 | 0.9820 |
| Prueba | 114 | 0.9737 | 0.9692 | 0.9970 |

La regresión logística clasificó correctamente 111 casos en prueba. La matriz de confusión registró dos muestras malignas predichas como benignas y una muestra benigna predicha como maligna. Los resultados describen una sola partición, que el equipo ya había utilizado en el curso anterior. Para explicar un caso, el código entrega la clase, la puntuación estimada y las tres contribuciones de mayor magnitud al logit.

## Mejora propuesta en la presentación del grupo

El grupo propuso usar recuperación aumentada por generación para fundamentar las explicaciones de Qwen con fuentes. La implementación emplea el recuperador léxico de la plantilla y un corpus pequeño con la ficha de UCI, la documentación metodológica de scikit-learn y el alcance de uso del proyecto. En tres preguntas de comprobación, la recuperación ubicó la fuente esperada en primer lugar las tres veces. La configuración sin recuperación devuelve cero fuentes. La comprobación verifica la conexión entre el corpus y el recuperador. Queda por medir la calidad de las respuestas generadas por Qwen y confirmar la aprobación docente de la mejora propuesta.

## Reproducción

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH = 'src'
python -m project.wdbc_cp2
```

La salida reproduce las métricas y el caso de validación de ejemplo. Para ejecutar la demostración de Qwen, configura `LLM_API_KEY`, `LLM_BASE_URL` y `LLM_MODEL` en el archivo local `.env` y agrega `--qwen-demo`. Las credenciales quedan en la configuración local.

- [Ficha de WDBC en UCI](https://doi.org/10.24432/C5DW2B)
- [Regresión logística en scikit-learn](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression)
