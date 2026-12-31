"""Build the CP3 review package only after all sixty real generations exist."""
from pathlib import Path
import csv
import hashlib
import json
import re
import shutil
import statistics
from html import escape

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / 'eval'
rows = [json.loads(x) for x in (EVAL / 'qwen_answers.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(rows) == 60 and len({(r['question_id'], r['condition']) for r in rows}) == 60
assert all(len([r for r in rows if r['condition'] == c]) == 30 for c in ['no_retrieval', 'rag'])
metrics = json.loads((EVAL / 'qwen_metrics.json').read_text(encoding='utf-8'))
baseline = json.loads((EVAL / 'baseline_metrics.json').read_text(encoding='utf-8'))
paired = {(r['question_id'], r['condition']): r for r in rows}
for condition in ['no_retrieval', 'rag']:
    selected = [r for r in rows if r['condition'] == condition]
    outside = [r for r in selected if r['category'] == 'fuera_alcance']
    # This is a visible wording detector; it is explicitly not factual scoring.
    abstains = lambda s: bool(re.search(r'no dispongo|no est[aá] disponible|no se dispone|no puedo', s, re.I))
    metrics[condition]['outside_n'] = len(outside)
    metrics[condition]['outside_detectable_abstentions'] = sum(abstains(r['answer']) for r in outside)
    metrics[condition]['median_generation_seconds'] = statistics.median(r['generation_seconds'] for r in selected)
    metrics[condition]['total_generation_seconds'] = sum(r['generation_seconds'] for r in selected)
rag_answerable = [r for r in rows if r['condition'] == 'rag' and r['expected_source']]
metrics['retrieval'] = {'n_answerable': len(rag_answerable), 'top1_expected_source_hits':
    sum(bool(r['context']) and r['context'][0]['id'] == r['expected_source'] for r in rag_answerable)}
metrics['outside_abstention_rule'] = 'Regex no dispongo|no está disponible|no se dispone|no puedo, case insensitive. Heurística, no evaluación de veracidad.'
(EVAL / 'qwen_metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding='utf-8')
with (EVAL / 'paired_comparison.csv').open('w', newline='', encoding='utf-8-sig') as stream:
    writer = csv.writer(stream)
    writer.writerow(['question_id', 'category', 'question', 'no_retrieval_answer', 'rag_answer', 'rag_source', 'no_retrieval_seconds', 'rag_seconds'])
    for key in sorted({r['question_id'] for r in rows}):
        a, b = paired[key, 'no_retrieval'], paired[key, 'rag']
        writer.writerow([key, a['category'], a['question'], a['answer'], b['answer'],
                         ','.join(x['id'] for x in b['context']), a['generation_seconds'], b['generation_seconds']])

labels = ['Sin recuperación', 'Con RAG']
cols = ['#60758a', '#087f8c']
fig, ax = plt.subplots(1, 3, figsize=(12, 3.5), layout='constrained')
for index, (key, title, total) in enumerate([
    ('responses_with_citation', 'Respuestas con alguna cita', 30),
    ('outside_detectable_abstentions', 'Abstención detectable fuera del corpus', 10)]):
    values = [metrics[c][key] for c in ['no_retrieval', 'rag']]
    ax[index].bar(labels, values, color=cols, width=.55)
    ax[index].set(ylim=(0, total * 1.2), ylabel='Número de respuestas', title=title)
    for j, val in enumerate(values): ax[index].text(j, val + total * .025, f'{val}/{total}', ha='center')
times = [metrics[c]['median_generation_seconds'] for c in ['no_retrieval', 'rag']]
ax[2].bar(labels, times, color=cols, width=.55)
ax[2].set(title='Tiempo mediano por respuesta', ylabel='Segundos', ylim=(0, max(times)*1.25))
for j, value in enumerate(times): ax[2].text(j, value+.4, f'{value:.1f} s', ha='center')
for a in ax:
    a.spines[['top', 'right']].set_visible(False)
    a.tick_params(axis='x', labelsize=8)
fig.savefig(EVAL / 'qwen_comparison.png', dpi=180)
plt.close(fig)

corrections = {
 'I06': 'Sin RAG interpreta la puntuación como rendimiento de implementación; con RAG la identifica como una predicción experimental.',
 'I08': 'Sin RAG confunde la contribución con normalización al intervalo [0,1]; con RAG describe correctamente valor transformado por coeficiente.'}
persistent = {
 'D03': 'Las dos condiciones inventan una densidad. El recuperador entrega por error el documento de límites, no el de datos: falla de recuperación seguida de una respuesta sin sustento.',
 'D10': 'Ninguna identifica el núcleo celular; con RAG se afirma erróneamente que se estudian células de la piel, aunque se recuperó la fuente correcta: falla del generador.'}
regression = {'O09': 'Sin RAG se abstiene. Con RAG inventa 56 ejemplos de prueba, aunque el corpus no contiene ese dato. La prueba del clasificador tiene 114, documentados aparte.'}
case_text = '# Análisis cualitativo asistido por IA\n\nRevisión del asistente, no evaluación humana independiente ni ciega. Los casos se seleccionaron después de ver las salidas y no estiman una tasa de calidad. Las respuestas completas están en eval/paired_comparison.csv.\n\n'
for heading, cases in [('Dos errores corregidos', corrections), ('Dos errores persistentes', persistent), ('Regresión observada', regression)]:
    case_text += '## ' + heading + '\n\n'
    for key, finding in cases.items():
        case_text += f"### {key}\n\n{finding}\n\nSin recuperación: {paired[key,'no_retrieval']['answer']}\n\nCon RAG: {paired[key,'rag']['answer']}\n\n"
case_text += '## Causas y siguiente ensayo\n\nRAG aporta evidencia, pero Qwen1.5B Q4_K_M no siempre la sigue ni cita. En D03 y D10 se debe comprobar el documento efectivamente recuperado antes de culpar al generador. Si la fuente es correcta y aun así se altera el hecho, la recuperación no basta. Para un ciclo nuevo, preparar un conjunto independiente de validación, examinar recuperación y generación por separado, y probar plantillas o modelos con mejor fidelidad. No se cambió la configuración tras ver estas preguntas.\n'
(ROOT / 'docs/cp3_error_analysis.md').write_text(case_text, encoding='utf-8')

def md_table():
    lines = ['| Medida | Sin recuperación | Con RAG | Cambio absoluto |', '|---|---:|---:|---:|']
    for label, key, unit in [('Respuestas con cita (n=30)', 'responses_with_citation', ''), ('Abstención detectable fuera del corpus (n=10)', 'outside_detectable_abstentions', ''), ('Respuestas truncadas (n=30)', 'truncated_responses', ''), ('Tiempo medio por respuesta (s)', 'mean_generation_seconds', 's')]:
        a, b = metrics['no_retrieval'][key], metrics['rag'][key]
        fmt = (lambda v: f'{v:.2f}') if unit else (lambda v: str(v))
        lines.append(f'| {label} | {fmt(a)} | {fmt(b)} | {b-a:+.2f} |')
    return '\n'.join(lines)

table_md = md_table()
exp = f'''# Registro de experimentos

## E01 - CP2 reproducido

Ejecución UTC: {baseline['timestamp_utc']}. Python {baseline['python']}; scikit-learn {baseline['sklearn']}. Semilla 2026; regresión logística C=1, max_iter=5000; imputación por mediana y escalado entrenados solamente sobre 341 filas. Validación y prueba: 114 filas cada una, disjuntas. Validación: exactitud 0.947368, balanceada 0.934818, AUC 0.981985. Prueba: exactitud 0.973684, balanceada 0.969246, AUC 0.997024. Matriz [[71,1],[2,40]]. Coincide con CP2. Es una reproducción, no mejora nueva ni validación clínica.

## E02 - Ablación pareada de Qwen/RAG

60 respuestas ejecutadas, 30 preguntas por condición. Modelo, revisión, cuantización y parámetros en configs/qwen_rag.json. Corpus y recuperador del CP2 sin cambios. Las preguntas quedaron fijadas antes de la primera respuesta; no hubo búsqueda de hiperparámetros. Mismo prompt de sistema, temperatura 0, semilla 2026 y máximo de 144 tokens; CPU local. Entrenamiento del LLM: ninguno. Costo contratado de API/GPU/AWS: ninguno.

{table_md}

Son indicadores mecánicos, no puntuaciones de veracidad. Una cita existente puede ser incorrecta y una abstención se detecta por expresiones, no por un juez. La comparación es exploratoria con preguntas sintéticas. No se interpreta una diferencia pequeña como ganancia general ni se extrapola a usuarios reales. Los tiempos dependen de la carga local y no prueban velocidad universal. La memoria de E02 no se registró entonces. E03 añade una medición posterior separada, con alcance y limitaciones explícitos.

El recuperador encuentra la fuente esperada en {metrics['retrieval']['top1_expected_source_hits']}/{metrics['retrieval']['n_answerable']} preguntas con fuente de referencia. Este resultado solo evalúa recuperación dentro del corpus de tres documentos. La comprobación anterior de CP2 3/3 usaba otras tres consultas conocidas y no es comparable con este conjunto nuevo.

Dos correcciones: I06 e I08. Dos fallos persistentes: D03 y D10. Regresión: O09 inventa 56 ejemplos con RAG. Detalles y respuestas en docs/cp3_error_analysis.md. Revisión cualitativa asistida por IA; revisión humana doble pendiente. No se afirma cumplimiento de esa fase del protocolo del artículo.

Artefactos: eval/qwen_manifest.json, qwen_answers.jsonl, qwen_metrics.json, paired_comparison.csv, human_review.csv, baseline_metrics.json, baseline_predictions.csv y los gráficos PNG. No se retocaron respuestas para mejorar los resultados.
'''
(ROOT / 'docs/experiments.md').write_text(exp, encoding='utf-8')
shutil.copyfile(ROOT / 'docs/decisions_cp3.md', ROOT / 'docs/decisions.md')

readme = f'''# Grupo 08 - WDBC y explicaciones con Qwen/RAG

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

{table_md}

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

CP2: [PR1 abierto](https://github.com/ia-upg-upeu/g08/pull/1). CP3: paquete preparado; la publicación y el comprobante Lamb se registran únicamente después de verificarlos. No se crea etiqueta de aceptación ni se fusiona sin revisión del profesor.
'''
# E03_ADDITIONAL_RESOURCE_PAGE
resource_path = EVAL / 'resource_probe/resource_metrics.json'
resource = json.loads(resource_path.read_text(encoding='utf-8')) if resource_path.exists() else None
if resource:
    a, b = resource['conditions']
    readme += f"""
## 12. Recursos medidos y presentación del CP3

Ensayo adicional E03 del 31/12/2026: tres preguntas por condición (D01, I01, O01), mismo modelo por SHA-256 y reinicio del servidor entre condiciones. CPU, dos hilos, contexto 2048 y cero capas en GPU. No se reconstruye la memoria de las 60 respuestas originales.

| Condición | Pico RSS del servidor (MiB) | Tiempo medio E03 (s), n=3 |
|---|---:|---:|
| Sin recuperación | {a['peak_server_rss_MiB']:.1f} | {a['mean_generation_seconds']:.2f} |
| Con RAG | {b['peak_server_rss_MiB']:.1f} | {b['mean_generation_seconds']:.2f} |

GetProcessMemoryInfo.PeakWorkingSetSize registra el máximo residente del proceso desde la carga hasta terminar tres preguntas. Excluye el cliente Python y el sistema operativo. No se controla la caché de archivos del SO ni la carga del equipo: la diferencia observada no demuestra un costo causal exclusivo de RAG. PrivateUsage figura por separado en los datos.

[Método y resultados E03](docs/resource_probe.md), [muestras](eval/resource_probe/memory_samples.csv), [métricas](eval/resource_probe/resource_metrics.json) y [respuestas del ensayo](eval/resource_probe/answers.jsonl).

Presentación: [PowerPoint editable de seis diapositivas](docs/presentations/cp3_avance.pptx), [PDF](docs/presentations/cp3_avance.pdf) y [guion de cinco minutos](docs/presentations/guion_cp3.md). El PDF del artículo y las diapositivas base quedan como antecedentes.

Para repetir E03 en Windows con los mismos pesos y el runtime oficial:

```powershell
$env:PYTHONPATH = "$PWD/src"
python -m project.measure_resources --server-exe "RUTA/llama-server.exe" --model-file "RUTA/qwen2.5-1.5b-instruct-q4_k_m.gguf"
```
"""
publication_path=ROOT/'docs/publicacion_cp3.json'
if publication_path.exists():
    publication=json.loads(publication_path.read_text(encoding='utf-8'))
    readme=readme.replace('CP3: paquete preparado; la publicación y el comprobante Lamb se registran únicamente después de verificarlos.', 'CP3: '+publication['pr_url']+' (abierto para revisión del profesor). El registro de Lamb se verifica por separado.')

(ROOT / 'README.md').write_text(readme, encoding='utf-8')
(ROOT / 'requirements-cp3.txt').write_text('numpy==2.5.5\nscipy==1.18.1\nscikit-learn==1.7.2\nmatplotlib==3.11.2\npandas==3.0.1\nreportlab==4.4.10\n', encoding='utf-8')

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleCP', fontName='Helvetica-Bold', fontSize=24, leading=29, textColor=colors.HexColor('#073c59'), spaceAfter=18))
styles.add(ParagraphStyle(name='HeadCP', fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=colors.HexColor('#087f8c'), spaceBefore=12, spaceAfter=8))
styles.add(ParagraphStyle(name='BodyCP', fontName='Helvetica', fontSize=10, leading=14, spaceAfter=8))
styles.add(ParagraphStyle(name='SmallCP', fontName='Helvetica', fontSize=8.5, leading=11, spaceAfter=5))
story=[]
def para(text, style='BodyCP'):
    return Paragraph(escape(text), styles[style])
def add(text, style='BodyCP'): story.append(para(text,style))
def table(data, widths):
    t=Table([[para(str(c),'SmallCP') for c in row] for row in data],colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e7f3f4')),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,-1),.4,colors.HexColor('#dce5e8'))]))
    story.append(t)
add('Grupo 08 | Inteligencia Artificial - UPeU','SmallCP')
add('Integrantes: Medalit Nieves Salcedo Rodriguez; Max Alejandro Huaranja Montaño; Miguel Alexander Alviry Zapata.','SmallCP')
add('Qwen con RAG: evidencia de ejecución y límites','TitleCP')
add('CP3 - comparación exploratoria de 60 respuestas. Preparación: 20/12/2026; ejecución: 21/12/2026 UTC. Informe asistido por IA, sin evaluaciones humanas atribuidas a integrantes.')
add('1. La clasificación del CP2 se reproduce','HeadCP')
add('Se conserva la partición 341/114/114, semilla 2026, y la regresión logística con imputación y escalado. RAG se aplica a las respuestas textuales y no cambia las predicciones del clasificador.')
table([['Conjunto','n','Exactitud','Balanceada','AUC'],['Validación',114,'94.74%','93.48%','0.9820'],['Prueba',114,'97.37%','96.92%','0.9970']],[3.7*cm,1*cm,3.2*cm,3.2*cm,3.2*cm])
story.append(Spacer(1,12));story.append(Image(str(EVAL/'baseline_evidence.png'),width=16.5*cm,height=6.6*cm))
add('La matriz de prueba coincide con CP2: 71 verdaderos negativos, 1 falso positivo, 2 falsos negativos y 40 verdaderos positivos. Los tres errores permanecen porque el clasificador no se modifica. El conjunto ya fue usado en el curso; no es validación clínica externa.','SmallCP')
story.append(PageBreak())
add('2. Una comparación controlada de la explicación','TitleCP')
add('Mismo Qwen2.5-1.5B-Instruct Q4_K_M, corpus de tres fragmentos, instrucciones, temperatura 0, semilla 2026 y límite de 144 tokens. Treinta preguntas por condición, con el orden de 60 ejecuciones aleatorizado. Sin entrenamiento ni servicio de pago.')
add('El CP2 no había medido respuestas de Qwen. Se evalúa ahora una ablación con y sin recuperación, no una mejora de AUC ni una comparación retroactiva con respuestas inexistentes.')
data=[['Indicador mecánico','Sin RAG','Con RAG','Cambio']]
for label,key in [('Con cita /30','responses_with_citation'),('Abstención detectable /10','outside_detectable_abstentions'),('Cortes por longitud /30','truncated_responses'),('Tiempo medio (s)','mean_generation_seconds')]:
    a,b=metrics['no_retrieval'][key],metrics['rag'][key]
    data.append([label,f'{a:.2f}' if isinstance(a,float) else a,f'{b:.2f}' if isinstance(b,float) else b,f'{b-a:+.2f}'])
table(data,[6.3*cm,2.8*cm,2.8*cm,2.4*cm])
story.append(Spacer(1,12));story.append(Image(str(EVAL/'qwen_comparison.png'),width=16.5*cm,height=4.8*cm))
add('Cómo leer estas cifras','HeadCP')
add('Una cita o una frase de abstención no prueba veracidad. La revisión humana doble y ciega del artículo está pendiente. Los tiempos son mediciones locales sujetas a carga, no un benchmark universal. La memoria de E02 no se registró entonces; E03 añade una medición posterior separada.')
add(f"Recuperación: fuente esperada en {metrics['retrieval']['top1_expected_source_hits']}/{metrics['retrieval']['n_answerable']} preguntas que tienen fuente de referencia. El corpus mínimo no representa una base clínica completa.")
story.append(PageBreak())
add('3. Correcciones y fallos observados','TitleCP')
add('Selección cualitativa del asistente después de revisar las respuestas; no es una evaluación humana independiente ni una tasa de calidad. Las salidas completas se preservan sin editar.')
for heading,cases in [('Errores corregidos',corrections),('Errores que persisten',persistent),('Una regresión con RAG',regression)]:
    add(heading,'HeadCP')
    for key,finding in cases.items():
        add(key+': '+finding)
        if key in ['I08','D10','O09']:
            add('Sin RAG: '+paired[key,'no_retrieval']['answer'],'SmallCP')
            add('Con RAG: '+paired[key,'rag']['answer'],'SmallCP')
add('Interpretación','HeadCP')
add('La evidencia recuperada puede corregir conceptos, pero el modelo no siempre la sigue ni cita. No se cambió el prompt tras ver los errores. El siguiente ciclo necesita validación independiente, examen separado de recuperación/generación y revisión humana. Un resultado negativo bien documentado es un avance, no una mejora que deba inventarse.')
story.append(PageBreak())
if resource:
    add('4. Ensayo adicional de recursos (E03)','TitleCP')
    add('Medición del 31/12/2026 con tres preguntas por condición: D01, I01 y O01. Se usa el mismo Qwen, la misma cuantización Q4_K_M y los pesos verificados por SHA-256. Se reinicia el servidor entre condiciones. Este ensayo no reconstruye la memoria de las 60 respuestas originales.')
    table([['Condición','n','Pico RSS (MiB)','Tiempo medio (s)']]+[[r['condition'],r['n_questions'],f"{r['peak_server_rss_MiB']:.1f}",f"{r['mean_generation_seconds']:.2f}"] for r in resource['conditions']],[5.2*cm,1.4*cm,4.5*cm,4.6*cm])
    add('Qué se midió','HeadCP')
    add('Windows GetProcessMemoryInfo.PeakWorkingSetSize: máximo residente del proceso servidor desde su arranque, incluida la carga del modelo, hasta completar las tres preguntas. Muestreo cada 0.2 s. PrivateUsage se registra por separado. El servidor usa CPU, dos hilos, contexto 2048 y ninguna capa en GPU. Se excluyen el cliente Python y el sistema operativo.')
    add('Alcance e interpretación','HeadCP')
    add('La caché de archivos del sistema y la carga del equipo no están controladas. Por eso no se atribuye toda la diferencia observada a RAG. Los tiempos de E03 corresponden a tres preguntas y no sustituyen la media de treinta respuestas de E02. No se deriva de esta medición una afirmación de exactitud factual.')
    add('Evidencia y reproducción','HeadCP')
    add('eval/resource_probe/resource_metrics.json contiene el resumen, las versiones, las preguntas y la huella del modelo. memory_samples.csv conserva las muestras y answers.jsonl las seis respuestas generadas. src/project/measure_resources.py reproduce el ensayo en Windows con el runtime y los pesos oficiales enlazados en README.')
    story.append(PageBreak())
add('5. Reproducción y revisión de entrega' if resource else '4. Reproducción y revisión de entrega','TitleCP')
add('Archivos para verificar','HeadCP')
for text in ['configs/qwen_rag.json: modelo, revisión, semilla, cuantización y parámetros.', 'eval/qwen_manifest.json: huellas SHA-256 de entradas y orden de ejecución.', 'eval/qwen_answers.jsonl y paired_comparison.csv: 60 respuestas, contexto y tiempos reales.', 'eval/baseline_metrics.json y baseline_predictions.csv: reproducción del clasificador.', 'docs/experiments.md, decisions.md y cp3_error_analysis.md: decisiones, comparación y errores.', 'eval/human_review.csv: rúbrica vacía para revisión humana pendiente.', 'docs/presentations/cp3_avance.pptx y .pdf: exposición breve de seis diapositivas.', 'docs/presentations/guion_cp3.md: guion con tiempos y preparación de preguntas.']:
    add(text)
add('Método y fuentes','HeadCP')
add('WDBC/UCI: https://doi.org/10.24432/C5DW2B. Datos públicos, 569 observaciones y 30 características; no se cargan datos privados de pacientes. Las preguntas sobre datos personales son sintéticas y el modelo no tiene acceso a esas personas.')
add('RAG: Lewis et al. (2020), https://arxiv.org/abs/2005.11401. Se adapta la idea de recuperar evidencia; no se reproduce su entrenamiento DPR/BART ni su escala. Qwen2.5: https://arxiv.org/abs/2412.15115. Pesos oficiales y revisión fija enlazados en README.')
add('Pendientes que no se presentan como terminados','HeadCP')
add('Revisión humana por dos evaluadores, aplicación CP4 integrada y validación con usuarios. El repositorio del curso requiere PR y revisión del profesor: este informe por sí solo no prueba envío ni aceptación en Lamb.')
add('Uso previsto','HeadCP')
add('Prototipo académico. No se utiliza para diagnóstico, tratamiento ni decisiones sobre pacientes. No se atribuyen calificaciones, aprobaciones formales ni contribuciones individuales sin evidencia.')

pdf_dir=ROOT/'docs';pdf_dir.mkdir(parents=True,exist_ok=True)
pdf=pdf_dir/'report-cp3.pdf'
def footer(canvas,doc):
    canvas.saveState();canvas.setStrokeColor(colors.HexColor('#087f8c'));canvas.line(42,39,A4[0]-42,39)
    canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#5a6d7a'));canvas.drawString(42,26,'Grupo 08 | CP3 | Evidencia reproducible - uso académico');canvas.drawRightString(A4[0]-42,26,str(doc.page));canvas.restoreState()
SimpleDocTemplate(str(pdf),pagesize=A4,rightMargin=42,leftMargin=42,topMargin=40,bottomMargin=48).build(story,onFirstPage=footer,onLaterPages=footer)
# PDF is already saved in docs/.
print(json.dumps({'pdf':str(pdf),'metrics':metrics},ensure_ascii=False,indent=2))
