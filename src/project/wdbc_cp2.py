"""Reproduce the Group 08 classifier and check its explanation retrieval layer."""

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .rag import Retriever, build_prompt, call_llm


ROOT = Path(__file__).resolve().parents[2]
SEED = 2026
QUESTIONS = {
    'datos-wdbc': '¿Cuál es la fuente de los datos WDBC y qué mide la base?',
    'regresion-logistica': '¿Qué significa la contribución al logit de una variable estandarizada?',
    'limites': '¿Para qué uso académico se permite la explicación y cómo se distingue de un diagnóstico?',
}


def fit_classifier():
    dataset = load_breast_cancer(as_frame=True)
    X = dataset.data
    y = (dataset.target == 0).astype(int)
    development, test = train_test_split(X.index, test_size=0.2, random_state=SEED, stratify=y)
    train, validation = train_test_split(
        development, test_size=0.25, random_state=SEED, stratify=y.loc[development]
    )
    assert len(set(train) | set(validation) | set(test)) == len(X)
    model = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(),
                          LogisticRegression(max_iter=5000, random_state=SEED))
    model.fit(X.loc[train], y.loc[train])
    return model, X, y, (train, validation, test)


def measure(model, X, y, indices):
    prediction = model.predict(X.loc[indices])
    scores = model.predict_proba(X.loc[indices])[:, 1]
    labels = y.loc[indices]
    return {
        'n': len(indices),
        'accuracy': round(accuracy_score(labels, prediction), 6),
        'balanced_accuracy': round(balanced_accuracy_score(labels, prediction), 6),
        'roc_auc': round(roc_auc_score(labels, scores), 6),
        'confusion_matrix_0_1': confusion_matrix(labels, prediction, labels=[0, 1]).tolist(),
    }


def case_metadata(model, X, index):
    row = X.loc[[index]]
    terms = model[:-1].transform(row)[0] * model[-1].coef_[0]
    major = np.argsort(-abs(terms))[:3]
    return {
        'id': f'wdbc-{index:03}',
        'predicted_class': int(model.predict(row)[0]),
        'malignancy_score': round(float(model.predict_proba(row)[0, 1]), 6),
        'largest_logit_terms': {X.columns[i]: round(float(terms[i]), 6) for i in major},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--qwen-demo', action='store_true', help='Use the configured LLM endpoint for one validation example')
    args = parser.parse_args()
    model, X, y, (train, validation, test) = fit_classifier()
    documents = [json.loads(line) for line in (ROOT / 'data/sample/wdbc_sources.jsonl').read_text(encoding='utf-8').splitlines()]
    retriever = Retriever(documents)
    checks = {key: [doc['id'] for doc in retriever.search(question, k=1)]
              for key, question in QUESTIONS.items()}
    assert all(found == [key] for key, found in checks.items()), checks
    result = {
        'seed': SEED,
        'train_n': len(train),
        'validation': measure(model, X, y, validation),
        'test': measure(model, X, y, test),
        'retrieval_smoke_check': {'no_retrieval_hits': 0, 'top_1_hits': len(checks), 'n': len(checks), 'retrieved': checks},
        'validation_example': case_metadata(model, X, validation[0]),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.qwen_demo:
        from .config import LLM_API_KEY, LLM_MODEL
        if not LLM_API_KEY or 'qwen' not in LLM_MODEL.casefold():
            parser.error('Configure LLM_API_KEY and a Qwen LLM_MODEL in .env.')
        question = QUESTIONS['regresion-logistica']
        case = json.dumps(result['validation_example'], ensure_ascii=False)
        print(call_llm(build_prompt(f'{question} Explica este caso académico: {case}', retriever.search(question))))


if __name__ == '__main__':
    main()
