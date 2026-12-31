# E03: ensayo adicional de recursos

Fecha: 31/12/2026. Modelo y parámetros idénticos a E02, verificados por SHA-256. Preguntas D01, I01, O01 por condición, elegidas como una consulta de cada categoría. Servidor nuevo por condición en 127.0.0.1; CPU, dos hilos, contexto 2048, sin capas en GPU.

| Condición | Preguntas | Pico RSS servidor (MiB) | Media de tiempo E03 (s) |
|---|---:|---:|---:|
| Sin recuperación | 3 | 1064.3 | 14.47 |
| Con RAG | 3 | 1426.9 | 19.75 |

El contador Windows GetProcessMemoryInfo.PeakWorkingSetSize registra el máximo de memoria residente de un proceso desde su inicio. Se muestrea a intervalos de 0.2 s desde la carga hasta terminar la tercera pregunta. Excluye cliente Python, SO y caché de archivos del sistema. PrivateUsage significa memoria privada comprometida y se conserva aparte. No se confunde esa magnitud con RSS ni se suma a ella.

Las muestras están en `eval/resource_probe/memory_samples.csv`, las seis salidas completas en `answers.jsonl` y el resumen con versiones en `resource_metrics.json`. Los logs brutos del servidor quedan como soporte local y no son necesarios para reproducir las cifras.

## Límites

Es un ensayo descriptivo posterior a E02. Las seis salidas nuevas no se mezclan con las sesenta respuestas originales. No se midió retrospectivamente la memoria original. Se reinicia el servidor, pero no se controla la caché de archivos del SO ni la carga del equipo. Una diferencia de RSS o latencia no demuestra un efecto causal exclusivo de RAG ni un benchmark universal.

El modelo permanece congelado. No se presentan como mediciones las estimaciones de memoria del artículo o de las diapositivas docentes.

## Reproducir

Instalar `requirements-cp3.txt` y obtener los pesos/runtime oficiales enlazados en README. Desde la raíz del proyecto:

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m project.measure_resources --server-exe "RUTA/llama-server.exe" --model-file "RUTA/qwen2.5-1.5b-instruct-q4_k_m.gguf"
```

No requiere credenciales ni API pagada. El ejecutor termina únicamente el servidor que él mismo inicia.
