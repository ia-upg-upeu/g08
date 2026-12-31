"""Reproduce CP2, export predictions and chart evidence without changing the model."""
import csv
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import sklearn
from sklearn.metrics import roc_curve

from .wdbc_cp2 import fit_classifier, measure


def main():
    start = time.perf_counter()
    model, X, y, (train, validation, test) = fit_classifier()
    elapsed = time.perf_counter() - start
    assert not (set(train) & set(validation) or set(train) & set(test) or set(validation) & set(test))
    assert len(train) == 341 and len(validation) == 114 and len(test) == 114
    result = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
              'python': platform.python_version(), 'sklearn': sklearn.__version__,
              'seed': 2026, 'train_n': len(train), 'fit_and_load_seconds': elapsed,
              'validation': measure(model, X, y, validation),
              'test': measure(model, X, y, test),
              'warning': 'Reproducción de CP2; no es un nuevo ajuste ni evidencia de eficacia clínica.'}
    assert result['validation']['confusion_matrix_0_1'] == [[70, 1], [5, 38]]
    assert result['test']['confusion_matrix_0_1'] == [[71, 1], [2, 40]]
    out = Path(__file__).resolve().parents[2] / 'eval'
    out.mkdir(exist_ok=True)
    (out / 'baseline_metrics.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    errors = []
    with (out / 'baseline_predictions.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow(['row_1_based', 'split', 'true_malignant', 'score_malignant', 'predicted_malignant'])
        for name, indices in [('train', train), ('validation', validation), ('test', test)]:
            scores = model.predict_proba(X.loc[indices])[:, 1]
            for index, score in zip(indices, scores):
                row = [int(index) + 1, name, int(y.loc[index]), float(score), int(score >= .5)]
                writer.writerow(row)
                if name == 'test' and row[2] != row[4]:
                    errors.append(row)
    (out / 'baseline_errors.json').write_text(json.dumps(errors, indent=2), encoding='utf-8')
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout='constrained')
    matrix = np.array(result['test']['confusion_matrix_0_1'])
    axes[0].imshow(matrix, cmap='Blues', vmin=0, vmax=80)
    for (i, j), count in np.ndenumerate(matrix):
        axes[0].text(j, i, str(count), ha='center', va='center', fontsize=18,
                     color='white' if count > 50 else '#16324f')
    axes[0].set(xticks=[0, 1], yticks=[0, 1], xticklabels=['Benigna', 'Maligna'],
                yticklabels=['Benigna', 'Maligna'], xlabel='Predicción', ylabel='Etiqueta real',
                title='CP2 reproducido | prueba n = 114')
    for name, indices in [('Validación', validation), ('Prueba', test)]:
        fpr, tpr, _ = roc_curve(y.loc[indices], model.predict_proba(X.loc[indices])[:, 1])
        auc = result['validation' if name == 'Validación' else 'test']['roc_auc']
        axes[1].step(fpr, tpr, where='post', label=f'{name}: AUC {auc:.4f}')
    axes[1].plot([0, 1], [0, 1], ':', color='gray')
    axes[1].set(xlabel='Tasa de falsos positivos', ylabel='Sensibilidad', title='Curvas ROC de la línea base')
    axes[1].legend(loc='lower right')
    fig.savefig(out / 'baseline_evidence.png', dpi=180)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
