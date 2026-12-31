# Grupo 08 - WDBC y explicaciones con Qwen/RAG

Inteligencia Artificial - Especialización en Ciencia de Datos, UPeU, 2026-2.

Integrantes: Medalit Nieves Salcedo Rodriguez; Max Alejandro Huaranja Montaño; Miguel Alexander Alviry Zapata. Código y documentación preparados con asistencia de IA; la revisión de cada integrante y sus commits propios no se simulan.

## 1. Problema y cliente

Prototipo académico para un usuario ficticio de docencia en ciencia de datos: distinguir predicciones numéricas de explicaciones y comprobar si recuperar evidencia reduce errores del generador. No hay paciente, institución clínica cliente ni validación de uso real.

PEAS: desempeño = clasificación y evidencia textual evaluadas por separado; entorno = datos WDBC públicos y corpus educativo; actuadores = predicción experimental y respuesta textual; sensores = características numéricas y pregunta del usuario.

## 2. Artículo y adaptación

Material presentado por el grupo: [informe](docs/base-paper-report.pdf) y [diapositivas del artículo](docs/presentations/base-paper.pptx). La capa de recuperación se inspira en [Lewis et al., RAG (2020)](https://arxiv.org/abs/2005.11401); usa [Qwen2.5](https://arxiv.org/abs/2412.15115). La adaptación léxica con Qwen congelado no reproduce DPR/BART ni sus cifras. No se atribuye una aprobación adicional del artículo base al docente sin constancia.

## 3. Datos

[WDBC/UCI](https://doi.org/10.24432/C5DW2B): 569 observaciones, 30 características. Etiqueta positiva = maligna. División estratificada 341/114/114, semilla 2026, como CP2. Datos incluidos en scikit-learn; no se cargan datos clínicos privados. Los tres fragmentos en data/sample/wdbc_sources.jsonl son el corpus de consulta del RAG y se distinguen de los datos de entrenamiento/prueba del clasificador. Las 30 preguntas sintéticas nuevas no se usaron para entrenar Qwen ni ajustar el recuperador.

## 4. Línea base y comparación

Clasificador CP2 reproducido: exactitud 97.37%, exactitud balanceada 96.92%, AUC 0.9970, n_test=114. No cambia con RAG, porque RAG actúa sobre la explicación y no sobre la predicción. [Evidencia numérica](eval/baseline_metrics.json).

La generación con Qwen no se había medido en CP2. La siguiente comparación corresponde a una nueva ablación controlada de CP3, no a métricas retroactivas del CP2:

| Medida | Sin recuperación | Con RAG | Cambio absoluto |
|---|---:|---:|---:|
| Respuestas con cita (n=30) | 0 | 1 | +1.00 |
| Abstención detectable fuera del corpus (n=10) | 10 | 9 | -1.00 |
| Respuestas truncadas (n=30) | 0 | 0 | +0.00 |
| Tiempo medio por respuesta (s) | 14.96 | 19.93 | +4.97 |

Son indicadores mecánicos; no demuestran exactitud factual. La revisión humana doble propuesta en el artículo sigue pendiente. [Protocolo](docs/cp3_protocol.md) y [registro experimental](docs/experiments.md).

![Clasificador reproducido](eval/baseline_evidence.png)
![Comparación exploratoria Qwen](eval/qwen_comparison.png)

## 5. Mejora acordada y ejecutada

La estudiante confirmó el 20/12/2026 que el profesor aprobó Qwen con RAG. Se ejecutó Qwen2.5-1.5B-Instruct GGUF oficial Q4_K_M, revisión fija, sin actualizaciones de parámetros. No se entrenó LoRA/QLoRA. La fuente de esa aprobación es la confirmación de la estudiante; no se adjunta constancia escrita. Configuración: configs/qwen_rag.json. Sesenta respuestas reales, sin API pagada, en eval/qwen_answers.jsonl.

RAG corrige I06/I08, pero persisten D03/D10 y aparece una afirmación no sustentada en O09. No se declara que el prototipo sea confiable para diagnóstico. [Análisis de errores](docs/cp3_error_analysis.md).

## 6. Aplicación CP4

Arquitectura ensayada: pregunta -> recuperador léxico opcional -> contexto -> Qwen local -> respuesta registrada. El clasificador WDBC se reproduce por separado. La integración de interfaz, validación con usuarios y revisión humana son trabajo posterior; el archivo app/app.py heredado de la plantilla no se presenta como aplicación final validada.

## 7. Riesgos y límites

Corpus mínimo, preguntas sintéticas, evaluación exploratoria y sin revisión humana doble. El modelo puede inventar información incluso con la fuente correcta; la ausencia de citas dificulta verificarla. No se seleccionó un modelo nuevo tras ver estas respuestas. El test WDBC ya se había utilizado en el curso y no es validación externa. E03 mide la memoria del servidor en una ejecución posterior. No hay validación clínica.

## 8. Reproducir

Python 3.12. Para reproducir la clasificación y gráficos, instalar requirements-cp3.txt. Para las 60 respuestas solo se requiere Python estándar y llama.cpp local:

```powershell
python -m pip install -r requirements-cp3.txt
$env:PYTHONPATH = "$PWD/src"
python -m project.verify_baseline
python -m project.build_report  # utiliza las 60 respuestas guardadas
```

Obtener el [GGUF oficial](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9) y [llama.cpp b13559](https://github.com/ggml-org/llama.cpp/releases/tag/b13559). Modelo: qwen2.5-1.5b-instruct-q4_k_m.gguf; SHA-256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e, comprobado antes de cargar. Los pesos y binarios no van al repositorio.

```powershell
llama-server.exe -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8087 --cors-origins localhost -c 2048 -t 2 -tb 2 -b 128 -ub 128 -np 1 -ngl 0
# En otra terminal, desde la raíz del repositorio:
$env:PYTHONPATH = "$PWD/src"
python -m project.qwen_evaluate
```

El ejecutor reanuda sin duplicar filas. Para repetir desde cero, conservar una copia de eval y ejecutar en una copia limpia del proyecto sin qwen_answers.jsonl ni qwen_manifest.json. Las respuestas guardadas no requieren tener el modelo instalado para revisarse. No hace falta configurar claves de API.

## 9. Evidencias e informe

[Respuestas pareadas](eval/paired_comparison.csv), [métricas](eval/qwen_metrics.json), [rúbrica humana pendiente](eval/human_review.csv), [informe CP3](docs/report-cp3.pdf), [decisiones](docs/decisions.md). El artículo anterior es un antecedente, no una versión que incluya estos nuevos experimentos.

## 10. Créditos

Plantilla del curso, scikit-learn y WDBC/UCI; pesos oficiales Qwen (Apache-2.0) y llama.cpp. Se conservan LICENSE y CONTRIBUTING.md. La asistencia de IA no representa contribuciones verificadas de los demás integrantes ni evaluaciones humanas.

## 11. Bitácora

CP2: [PR1 abierto](https://github.com/ia-upg-upeu/g08/pull/1). CP3: [PR2 abierto para revisión del profesor](https://github.com/ia-upg-upeu/g08/pull/2). El registro de Lamb se verifica por separado; el detalle sigue cerrado y no permitió actualizar los archivos. No se crea etiqueta de aceptación ni se fusiona sin revisión del profesor.

## 12. Recursos medidos y presentación del CP3

Ensayo adicional E03 del 31/12/2026: tres preguntas por condición (D01, I01, O01), mismo modelo por SHA-256 y reinicio del servidor entre condiciones. CPU, dos hilos, contexto 2048 y cero capas en GPU. No se reconstruye la memoria de las 60 respuestas originales.

| Condición | Pico RSS del servidor (MiB) | Tiempo medio E03 (s), n=3 |
|---|---:|---:|
| Sin recuperación | 1064.3 | 14.47 |
| Con RAG | 1426.9 | 19.75 |

GetProcessMemoryInfo.PeakWorkingSetSize registra el máximo residente del proceso desde la carga hasta terminar tres preguntas. Excluye el cliente Python y el sistema operativo. No se controla la caché de archivos del SO ni la carga del equipo: la diferencia observada no demuestra un costo causal exclusivo de RAG. PrivateUsage figura por separado en los datos.

[Método y resultados E03](docs/resource_probe.md), [muestras](eval/resource_probe/memory_samples.csv), [métricas](eval/resource_probe/resource_metrics.json) y [respuestas del ensayo](eval/resource_probe/answers.jsonl).

Presentación: [PowerPoint editable de seis diapositivas](docs/presentations/cp3_avance.pptx), [PDF](docs/presentations/cp3_avance.pdf) y [guion de cinco minutos](docs/presentations/guion_cp3.md). El PDF del artículo y las diapositivas base quedan como antecedentes.

Para repetir E03 en Windows con los mismos pesos y el runtime oficial:

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m project.measure_resources --server-exe "RUTA/llama-server.exe" --model-file "RUTA/qwen2.5-1.5b-instruct-q4_k_m.gguf"
```
