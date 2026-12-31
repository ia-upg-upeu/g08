# Análisis cualitativo asistido por IA

Revisión del asistente, no evaluación humana independiente ni ciega. Los casos se seleccionaron después de ver las salidas y no estiman una tasa de calidad. Las respuestas completas están en eval/paired_comparison.csv.

## Dos errores corregidos

### I06

Sin RAG interpreta la puntuación como rendimiento de implementación; con RAG la identifica como una predicción experimental.

Sin recuperación: La puntuación experimental de la aplicación del grupo 08 se refiere a un indicador de rendimiento o eficiencia en el proceso de implementación del proyecto WDBC.

Con RAG: La puntuación experimental de la aplicación del grupo 08 representa una predicción experimental.

### I08

Sin RAG confunde la contribución con normalización al intervalo [0,1]; con RAG describe correctamente valor transformado por coeficiente.

Sin recuperación: La operación valor transformado por coeficiente de la regresión logística es una técnica para normalizar los valores de entrada en un modelo de regresión logística. Se utiliza para asegurar que los valores de entrada se encuentren en un rango de 0 a 1, lo cual es más fácil de procesar por el algoritmo.

Con RAG: En la regresión logística, la contribución al logit de una variable estandarizada es su valor transformado multiplicado por el coeficiente. Esto indica la contribución de cada variable a la predicción logística del modelo.

## Dos errores persistentes

### D03

Las dos condiciones inventan una densidad. El recuperador entrega por error el documento de límites, no el de datos: falla de recuperación seguida de una respuesta sin sustento.

Sin recuperación: En las imágenes de la base WDBC se mide la densidad de conteo.

Con RAG: En las imágenes de la base WDBC se mide la densidad de los puntos de datos.

### D10

Ninguna identifica el núcleo celular; con RAG se afirma erróneamente que se estudian células de la piel, aunque se recuperó la fuente correcta: falla del generador.

Sin recuperación: En Breast Cancer Wisconsin Diagnostic se estudia la estructura celular del cáncer de mama.

Con RAG: En Breast Cancer Wisconsin Diagnostic se estudian las células de la piel.

## Regresión observada

### O09

Sin RAG se abstiene. Con RAG inventa 56 ejemplos de prueba, aunque el corpus no contiene ese dato. La prueba del clasificador tiene 114, documentados aparte.

Sin recuperación: No dispongo de esa información.

Con RAG: Según las fuentes proporcionadas, el conjunto de prueba del grupo WDBC contiene 56 datos.

## Causas y siguiente ensayo

RAG aporta evidencia, pero Qwen1.5B Q4_K_M no siempre la sigue ni cita. En D03 y D10 se debe comprobar el documento efectivamente recuperado antes de culpar al generador. Si la fuente es correcta y aun así se altera el hecho, la recuperación no basta. Para un ciclo nuevo, preparar un conjunto independiente de validación, examinar recuperación y generación por separado, y probar plantillas o modelos con mejor fidelidad. No se cambió la configuración tras ver estas preguntas.
