"""Mesin inferensi Random Forest tanpa ketergantungan scikit-learn.

Model dilatih dengan scikit-learn (lihat simulasi_rf.py) lalu setiap pohon
diekspor ke data/rf_model.json. Prediksi di sini menelusuri pohon yang sama
sehingga hasilnya identik dengan RandomForestClassifier.predict_proba().
"""
import json
import os
import struct

_MODEL = None
_MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'rf_model.json')


def _f32(value):
    # scikit-learn membandingkan fitur dalam presisi float32
    return struct.unpack('f', struct.pack('f', float(value)))[0]


def get_model():
    global _MODEL
    if _MODEL is None:
        with open(_MODEL_PATH, encoding='utf-8') as fh:
            _MODEL = json.load(fh)
    return _MODEL


def predict_proba(features):
    """features: dict berisi nilai untuk setiap nama di model['features']."""
    model = get_model()
    x = [_f32(features.get(name, 0.0)) for name in model['features']]
    n_cls = len(model['classes'])
    acc = [0.0] * n_cls
    for tree in model['trees']:
        left, right = tree['left'], tree['right']
        feat, thr = tree['feature'], tree['threshold']
        node = 0
        while left[node] != -1:
            node = left[node] if x[feat[node]] <= thr[node] else right[node]
        leaf = tree['value'][node]
        for k in range(n_cls):
            acc[k] += leaf[k]
    n_trees = len(model['trees'])
    return {cls: acc[k] / n_trees for k, cls in enumerate(model['classes'])}


def metrics():
    return get_model().get('metrics', {})
