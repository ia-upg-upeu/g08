# Guion del avance CP3: cinco minutos

Seis diapositivas, cinco minutos de exposición y tres de retroalimentación, según la guía postclase de sesión 7. Las notas del PowerPoint amplían estos apoyos. El siguiente reparto es una propuesta para ensayar y acordar entre integrantes, no un registro de participación realizada.

| Diapositiva | Tiempo | Acumulado | Reparto sugerido |
|---|---:|---:|---|
| 1. Recordatorio | 0:30 | 0:30 | Medalit |
| 2. Línea base | 0:45 | 1:15 | Medalit |
| 3. Mejora aplicada | 1:00 | 2:15 | Max |
| 4. Comparación | 1:30 | 3:45 | Max |
| 5. Errores y limitaciones | 0:45 | 4:30 | Miguel |
| 6. Próximos pasos | 0:30 | 5:00 | Miguel |

## 1. Recordatorio, 30 segundos

“Nuestro proyecto tiene un propósito educativo. Buscamos que un estudiante distinga una predicción numérica de una explicación sustentada. Partimos del clasificador WDBC del CP2 y evaluamos la mejora acordada: aportar documentos a Qwen mediante RAG. Nos apoyamos en la idea de recuperación de Lewis y colaboradores, adaptada a un corpus pequeño. Preguntamos qué cambia al proporcionar fuentes al mismo generador.”

## 2. Línea base, 45 segundos

“Usamos las 569 muestras públicas de WDBC y sus treinta variables. Reservamos 341 para entrenamiento, 114 para validación y 114 para prueba, con semilla 2026. La regresión logística incorpora imputación y escalado ajustados con entrenamiento. En prueba acierta 111 de 114 muestras: exactitud 97.37 % y AUC 0.9970. La matriz contiene dos falsos negativos y un falso positivo. RAG no cambia esas predicciones: interviene en la explicación textual. Esta prueba histórica no es una validación clínica externa.”

## 3. Mejora aplicada, 60 segundos

“Comparamos Qwen2.5 de 1.5 mil millones de parámetros con y sin recuperación. Conservamos la cuantización Q4_K_M, temperatura cero, semilla 2026 y máximo de 144 tokens. Los pesos permanecen congelados; no ejecutamos LoRA ni QLoRA. En la condición RAG, un recuperador léxico selecciona un fragmento de un corpus de tres documentos sobre datos, interpretación y límites. Lo añade como contexto al mismo prompt. Evaluamos las mismas treinta preguntas por condición y guardamos sesenta respuestas, contextos y tiempos. No cambiamos el prompt después de observar los errores. La comparación estudia esa adaptación y no reproduce el entrenamiento ni la escala del artículo original.”

## 4. Comparación, 90 segundos

“En las treinta preguntas por condición, las respuestas con una cita detectable pasan de cero a una. Entre las diez preguntas fuera del corpus, la abstención detectable pasa de diez a nueve. No hubo salidas cortadas por longitud. El tiempo medio pasa de 14.96 a 19.93 segundos. Estos indicadores son mecánicos: una cita puede ser incorrecta y detectar una frase de abstención no equivale a evaluar veracidad. El recuperador localiza la fuente esperada en diecinueve de veinte preguntas que sí tienen una fuente de referencia.

Además, realizamos un ensayo posterior de recursos con tres preguntas por condición y reinicio del servidor. El pico de memoria residente del servidor fue 1064.3 MiB sin recuperación y 1426.9 MiB con RAG. El contador incluye la carga del modelo y la generación, y excluye el cliente Python y el sistema operativo. La caché y la carga del equipo no están controladas. Por eso no atribuimos toda esa diferencia a RAG ni la presentamos como la memoria de las sesenta respuestas originales.”

## 5. Errores y limitaciones, 45 segundos

“En I06 e I08, RAG corrige interpretaciones sobre el carácter experimental y la contribución de una variable al logit. Persisten dos tipos de fallo: en D03 la recuperación elige una fuente equivocada; en D10 el modelo altera el hecho aunque recibe la fuente correcta. En O09 aparece una regresión: inventa 56 ejemplos de prueba sin sustento. Son casos cualitativos seleccionados después de revisar las respuestas. Falta la doble revisión humana. La evidencia actual no demuestra una mejora general de confiabilidad.”

## 6. Próximos pasos, 30 segundos

“Para el CP4, integraremos la consulta y las fuentes en una interfaz que permita verificar el documento recuperado. Ampliaremos el corpus y prepararemos validación independiente. Separaremos la evaluación del recuperador de la del generador y realizaremos revisión humana. El uso previsto sigue siendo educativo. La prioridad es comprobar fidelidad y límites antes de proponer un uso real.”

## Preguntas para preparar

- **¿Entrenaron el LLM?** No. La mejora acordada y ejecutada fue RAG con Qwen congelado. El clasificador del CP2 se reproduce por separado.
- **¿Mejoró la AUC al añadir RAG?** La AUC corresponde al clasificador y no cambia con la generación textual.
- **¿RAG mejora la confiabilidad?** Corrige algunos casos, pero también conserva errores y crea una afirmación sin sustento. No se demuestra una mejora general.
- **¿Qué mide la memoria?** Pico residente del proceso servidor en E03, durante carga y tres preguntas. No incluye cliente ni SO y no reconstruye E02.
- **¿Por qué difieren los picos entre condiciones?** Además del contexto, influyen páginas residentes, caché y carga. El ensayo no aísla causalmente cada factor.
- **¿Está lista la revisión humana?** La rúbrica existe, pero permanece sin puntuaciones humanas. No se atribuyen evaluaciones a integrantes que no las realizaron.

## Antes de exponer

Abrir PPTX o PDF y ensayar con cronómetro. Cada integrante debe verificar sus cifras y practicar el traspaso de palabra. Usar las salidas guardadas como respaldo si el servidor local no está disponible; el ensayo de cinco minutos no requiere volver a generar sesenta respuestas. El ensayo oral y la revisión humana requieren participación real del grupo.
