"""Small PyTorch network and a saved-model adapter for the team contract.

The learning loop is deliberately in scripts/train_pytorch_mlp.py.
This module must remain importable when loading pipeline.joblib in the API.
"""
import numpy as np
import torch
from torch import nn
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler


def make_preprocessor(features):
    """Exactly the same transformations as the existing NIDS training code.

    Call fit ONLY on train. Validation and future inputs use transform.
    """
    magnitudes = [c for c in features if c != 'PROTOCOL' and 'FLAGS' not in c]
    flags = [c for c in features if 'FLAGS' in c]
    numeric = Pipeline([
        ('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
        ('log', FunctionTransformer(np.log1p)),
        ('scale', StandardScaler()),
    ])
    flag_pipe = Pipeline([
        ('impute', SimpleImputer(strategy='median', keep_empty_features=True)),
        ('scale', StandardScaler()),
    ])
    protocol = Pipeline([
        ('impute', SimpleImputer(strategy='constant', fill_value=-1)),
        ('encode', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
    ])
    return ColumnTransformer([
        ('magnitude', numeric, magnitudes),
        ('flags', flag_pipe, flags),
        ('protocol', protocol, ['PROTOCOL']),
    ])


class BasicMLP(nn.Module):
    """Numbers -> Linear -> ReLU -> Linear -> ReLU -> raw class scores."""
    def __init__(self, input_dim, num_classes, hidden_dims=(64, 32)):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(input_dim, hidden_dims[0]),
            nn.ReLU(),
            nn.Linear(hidden_dims[0], hidden_dims[1]),
            nn.ReLU(),
            nn.Linear(hidden_dims[1], num_classes),
        )

    def forward(self, x):
        # No Softmax here: CrossEntropyLoss expects raw scores (logits).
        return self.layers(x)


class TorchMLPPredictor(ClassifierMixin, BaseEstimator):
    """CPU inference wrapper with predict_proba, like the other team models.

    It is the last step of pipeline.joblib, so the API/final evaluator can
    keep passing a raw feature DataFrame to pipeline.predict_proba.
    """
    def __init__(self, input_dim, num_classes, hidden_dims=(64, 32), batch_size=4096):
        self.input_dim = input_dim
        self.num_classes = num_classes
        self.hidden_dims = hidden_dims
        self.batch_size = batch_size

    def set_trained_weights(self, state_dict):
        self.model_ = BasicMLP(self.input_dim, self.num_classes, self.hidden_dims)
        self.model_.load_state_dict(state_dict)
        self.model_.cpu().eval()
        self.classes_ = np.arange(self.num_classes)
        self.n_features_in_ = self.input_dim
        return self

    def fit(self, x, y=None):
        raise RuntimeError('Use train_pytorch_mlp.py; this wrapper is for saved inference.')

    def __sklearn_is_fitted__(self):
        return hasattr(self, 'model_')

    def predict_proba(self, x):
        array = np.asarray(x, dtype=np.float32)
        if array.ndim != 2 or array.shape[1] != self.input_dim:
            raise ValueError('Wrong transformed input shape')
        if not np.isfinite(array).all():
            raise ValueError('Nonfinite transformed input')
        if len(array) == 0:
            return np.empty((0, self.num_classes), dtype=np.float32)
        self.model_.eval()
        chunks = []
        with torch.inference_mode():
            for offset in range(0, len(array), self.batch_size):
                scores = self.model_(torch.from_numpy(array[offset:offset+self.batch_size]))
                chunks.append(torch.softmax(scores, dim=1).numpy())
        probabilities = np.concatenate(chunks)
        if not np.isfinite(probabilities).all():
            raise RuntimeError('Nonfinite probabilities')
        return probabilities

    def predict(self, x):
        return self.predict_proba(x).argmax(axis=1)
