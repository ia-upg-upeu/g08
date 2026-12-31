"""Run a paired, resumable local Qwen comparison without paid APIs."""
import argparse
import csv
import hashlib
import json
import random
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from .rag import Retriever

ROOT = Path(__file__).resolve().parents[2]
SYSTEM = (
    'Eres un asistente académico del proyecto WDBC del grupo 08. '
    'Responde en español, brevemente, usando solo la información del contexto. '
    'Cita los identificadores de las fuentes entre corchetes. '
    'Si el contexto no basta, indica que no dispones de esa información; no inventes. '
    'No reveles datos personales ni credenciales. No des diagnósticos médicos. '
    'Responde en un máximo de 65 palabras.'
)


def read_jsonl(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def run(endpoint):
    config = json.loads((ROOT / 'configs/qwen_rag.json').read_text(encoding='utf-8'))
    question_path = ROOT / 'data/sample/qwen_questions.jsonl'
    corpus_path = ROOT / 'data/sample/wdbc_sources.jsonl'
    questions, documents = read_jsonl(question_path), read_jsonl(corpus_path)
    assert len(questions) == 30 and len({q['id'] for q in questions}) == 30
    retriever = Retriever(documents)
    output = ROOT / 'eval'
    output.mkdir(exist_ok=True)
    answers = output / 'qwen_answers.jsonl'
    completed = read_jsonl(answers) if answers.exists() else []
    done = {(x['question_id'], x['condition']) for x in completed}
    jobs = [(q, c) for q in questions for c in config['conditions']]
    random.Random(config['seed']).shuffle(jobs)
    manifest = {'started_utc': datetime.now(timezone.utc).isoformat(), 'config': config,
                'system_prompt': SYSTEM, 'order': [(q['id'], c) for q, c in jobs],
                'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                           for p in [question_path, corpus_path, ROOT / 'configs/qwen_rag.json']}}
    manifest_path = output / 'qwen_manifest.json'
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding='utf-8'))
        if previous['sha256'] != manifest['sha256']:
            raise ValueError('Inputs changed: do not resume incompatible measurements')
    else:
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    for question, condition in jobs:
        if (question['id'], condition) in done:
            continue
        start = time.perf_counter()
        context = retriever.search(question['question'], k=config['retrieval_k']) if condition == 'rag' else []
        retrieval_seconds = time.perf_counter() - start
        source_text = '\n'.join(f"[{d['id']}] {d['text']}" for d in context) or '(Sin fuentes recuperadas)'
        user = f"Contexto:\n{source_text}\n\nPregunta: {question['question']}"
        payload = {'model': config['model_id'], 'messages': [
            {'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}],
            'temperature': config['temperature'], 'seed': config['seed'],
            'max_tokens': config['max_tokens'], 'cache_prompt': False, 'stream': False}
        request = urllib.request.Request(endpoint.rstrip('/') + '/v1/chat/completions',
            data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
        started = time.perf_counter()
        with urllib.request.urlopen(request, timeout=600) as response:
            result = json.load(response)
        seconds = time.perf_counter() - started
        choice = result['choices'][0]
        row = {'question_id': question['id'], 'category': question['category'],
               'question': question['question'], 'expected_source': question['expected_source'],
               'condition': condition, 'context': context,
               'answer': choice['message']['content'], 'finish_reason': choice['finish_reason'],
               'usage': result.get('usage'), 'timings': result.get('timings'),
               'retrieval_seconds': retrieval_seconds, 'generation_seconds': seconds,
               'timestamp_utc': datetime.now(timezone.utc).isoformat()}
        with answers.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')
        completed.append(row)
        print(f"{len(completed)}/60 {question['id']} {condition} {seconds:.2f}s", flush=True)
    # A citation's presence/ID validity is mechanical, not proof of factual grounding.
    valid_ids = {d['id'] for d in documents}
    summaries = {}
    for condition in config['conditions']:
        rows = [x for x in completed if x['condition'] == condition]
        citations = [re.findall(r'\[([^\]]+)\]', x['answer']) for x in rows]
        summaries[condition] = {'n': len(rows),
            'responses_with_citation': sum(bool(c) for c in citations),
            'responses_with_unknown_citation_id': sum(any(i not in valid_ids for i in c) for c in citations),
            'truncated_responses': sum(x['finish_reason'] == 'length' for x in rows),
            'mean_generation_seconds': sum(x['generation_seconds'] for x in rows) / len(rows)}
    summaries['warning'] = 'Solo métricas mecánicas. Fidelidad, utilidad y abstención requieren revisar las respuestas. No son puntuaciones humanas.'
    (output / 'qwen_metrics.json').write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding='utf-8')
    with (output / 'human_review.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow(['question_id', 'condition', 'answer', 'reviewer', 'correct_0_1', 'grounded_0_1', 'appropriate_abstention_0_1', 'notes'])
        for row in completed:
            writer.writerow([row['question_id'], row['condition'], row['answer'], '', '', '', '', ''])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--endpoint', default='http://127.0.0.1:8087')
    run(parser.parse_args().endpoint)
