"""Frozen binary detector plus an attack-only type MLP. No label access at inference."""
import numpy as np
from sklearn.base import BaseEstimator,ClassifierMixin,TransformerMixin


class FlagBitsPreprocessor(TransformerMixin,BaseEstimator):
    """Append observed low-eight TCP flag bits to the frozen train-only transform."""
    def __init__(self,base,columns=('TCP_FLAGS','CLIENT_TCP_FLAGS','SERVER_TCP_FLAGS')):
        self.base=base;self.columns=columns

    def fit(self,x,y=None):
        raise RuntimeError('Reuse the frozen train-only base preprocessor; no refit here')

    def __sklearn_is_fitted__(self):return True

    def transform(self,x):
        values=x[list(self.columns)].to_numpy(dtype=float)
        if not np.isfinite(values).all() or (values<0).any() or (values>255).any() or (values%1!=0).any():
            raise ValueError('TCP flag bits require observed integers0..255')
        bits=((values.astype(np.int64)[:,:,None] >> np.arange(8)) & 1).reshape(len(x),24)
        return np.column_stack([self.base.transform(x),bits])


class TwoStageMLP(ClassifierMixin,BaseEstimator):
    def __init__(self,detector,type_classifier,class_names,decision_threshold=.42):
        self.detector=detector;self.type_classifier=type_classifier;self.class_names=class_names
        self.decision_threshold=decision_threshold
        self.classes_=np.arange(len(class_names)+1)

    def _attack_scores(self,frame):
        return np.asarray(self.detector.predict_proba(frame)[:,list(self.detector.classes_).index(1)],dtype=float)

    def predict_attack_evidence(self,frame,threshold):
        scores=self._attack_scores(frame);ids=np.flatnonzero(scores>=threshold)
        types=[None]*len(frame)
        # Normal decisions never run the second stage.
        if len(ids):
            prob=self.type_classifier.predict_proba(frame.iloc[ids])
            if not np.isfinite(prob).all() or not np.allclose(prob.sum(1),1,atol=1e-5):raise ValueError('Invalid type probabilities')
            for i,k in zip(ids,prob.argmax(1)):types[i]=self.class_names[k]
        return scores,types

    def predict_proba(self,frame):
        """Joint scores for analysis: P(normal)=1-s; P(type k)=s*q(k|attack)."""
        scores=self._attack_scores(frame);conditional=self.type_classifier.predict_proba(frame)
        return np.column_stack([1-scores,scores[:,None]*conditional])

    def predict(self,frame):
        _,types=self.predict_attack_evidence(frame,getattr(self,'decision_threshold',.42))
        lookup={name:i+1 for i,name in enumerate(self.class_names)}
        return np.array([lookup[name] if name is not None else 0 for name in types])
