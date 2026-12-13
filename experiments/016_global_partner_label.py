"""Parse koi_quarters bitmask into numeric features."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline

from sklearn.neighbors import BallTree

from autofit.core import evaluate, get_model, unlabeled_rows


class QuarterBits(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = X.copy()
        q = X["koi_quarters"]

        def parse(v):
            if v is None or (isinstance(v, float) and np.isnan(v)):
                return None
            s = str(v).strip()
            if s.endswith(".0"):
                s = s[:-2]
            if not s or not set(s) <= {"0", "1"}:
                return None
            return s.zfill(32)[:32]

        parsed = [parse(v) for v in q]
        n = np.full(len(X), np.nan)
        first = np.full(len(X), np.nan)
        last = np.full(len(X), np.nan)
        gaps = np.full(len(X), np.nan)
        for i, s in enumerate(parsed):
            if s is None:
                continue
            idx = [j for j, ch in enumerate(s) if ch == "1"]
            n[i] = len(idx)
            if idx:
                first[i] = idx[0]
                last[i] = idx[-1]
                gaps[i] = idx[-1] - idx[0] + 1 - len(idx)
        X["q_n"] = n
        X["q_first"] = first
        X["q_last"] = last
        X["q_gaps"] = gaps
        return X.drop(columns=["koi_quarters"])


def _star_key(X):
    ra = pd.to_numeric(X["ra"], errors="coerce").round(5).astype(str)
    dec = pd.to_numeric(X["dec"], errors="coerce").round(5).astype(str)
    return (ra + "_" + dec).values


class SiblingLabels(BaseEstimator, TransformerMixin):
    """Counts of labels of other KOIs on the same star, learned from training rows."""

    def fit(self, X, y=None):
        self._learn(X, y)
        return self

    def _learn(self, X, y):
        y = np.asarray(y).astype(str)
        self.classes_ = sorted(set(y))
        keys = _star_key(X)
        df = pd.DataFrame({"k": keys, "y": y})
        self.table_ = pd.crosstab(df["k"], df["y"]).reindex(columns=self.classes_, fill_value=0)
        return keys, y

    def _features(self, X, counts):
        X = X.copy()
        tot = counts.sum(axis=1)
        X["sib_n"] = tot
        with np.errstate(divide="ignore", invalid="ignore"):
            for j, c in enumerate(self.classes_):
                X["sib_frac_" + c.replace(" ", "_")] = np.where(tot > 0, counts[:, j] / tot, np.nan)
        return X

    def fit_transform(self, X, y=None):
        keys, y = self._learn(X, y)
        counts = self.table_.reindex(keys).fillna(0).values.astype(float)
        own = (np.array(self.classes_)[None, :] == y[:, None]).astype(float)
        return self._features(X, counts - own)

    def transform(self, X):
        keys = _star_key(X)
        counts = self.table_.reindex(keys).fillna(0).values.astype(float)
        return self._features(X, counts)


class EphemerisMatch(BaseEstimator, TransformerMixin):
    """Period matches with KOIs on other nearby stars (reference = training + unlabeled rows, stored in fit)."""

    radius_arcmin = 30.0
    ratios = np.log(np.array([1.0, 2.0, 0.5, 3.0, 1.0 / 3.0]))

    @staticmethod
    def _cols(X):
        ra = np.radians(pd.to_numeric(X["ra"], errors="coerce").values.astype(float))
        dec = np.radians(pd.to_numeric(X["dec"], errors="coerce").values.astype(float))
        p = pd.to_numeric(X["koi_period"], errors="coerce").values.astype(float)
        mag = pd.to_numeric(X["koi_kepmag"], errors="coerce").values.astype(float)
        t0 = pd.to_numeric(X["koi_time0bk"], errors="coerce").values.astype(float)
        return ra, dec, p, mag, _star_key(X), t0

    def fit(self, X, y=None):
        ref = X
        lab = np.asarray(y).astype(object) if y is not None else np.full(len(X), None, dtype=object)
        self.classes_ = sorted(set(lab[pd.notna(lab)].astype(str)))
        extra = unlabeled_rows()
        if extra is not None and len(extra):
            ref = pd.concat([X, extra[X.columns.intersection(extra.columns)]], ignore_index=True)
            lab = np.concatenate([lab, np.full(len(extra), None, dtype=object)])
        ra, dec, p, mag, key, t0 = self._cols(ref)
        ok = np.isfinite(ra) & np.isfinite(dec) & np.isfinite(p) & (p > 0)
        # dedupe identical KOIs (same star + period)
        d = pd.DataFrame({"k": key[ok], "p": np.round(p[ok], 6), "i": np.where(ok)[0]}).drop_duplicates(["k", "p"])
        idx = d["i"].values
        self.ra_, self.dec_, self.p_, self.mag_, self.key_, self.t0_ = ra[idx], dec[idx], p[idx], mag[idx], key[idx], t0[idx]
        o = np.argsort(self.p_)
        self.order_ = o
        self.lp_sorted_ = np.log(self.p_[o])
        self.lab_ = lab[idx]
        self.tree_ = BallTree(np.c_[self.dec_, self.ra_], metric="haversine")
        return self

    def transform(self, X):
        ra, dec, p, mag, key, t0 = self._cols(X)
        n = len(X)
        phase = np.full(n, np.nan)
        g_dev = np.full(n, np.nan); g_sep = np.full(n, np.nan); g_phase = np.full(n, np.nan)
        K = 6
        gplab = {c: np.full(n, np.nan) for c in self.classes_}
        for i in range(n):
            if not (np.isfinite(p[i]) and p[i] > 0):
                continue
            lp = np.log(p[i])
            s = np.searchsorted(self.lp_sorted_, lp)
            cand = self.order_[max(0, s - K):s + K]
            cand = cand[self.key_[cand] != key[i]]
            if len(cand) == 0:
                continue
            dv = np.abs(np.log(self.p_[cand]) - lp)
            b = cand[np.argmin(dv)]
            g_dev[i] = np.log10(dv.min() + 1e-7)
            if np.isfinite(ra[i]):
                c = np.sin(dec[i]) * np.sin(self.dec_[b]) + np.cos(dec[i]) * np.cos(self.dec_[b]) * np.cos(ra[i] - self.ra_[b])
                g_sep[i] = np.degrees(np.arccos(np.clip(c, -1, 1))) * 60.0
            ph = ((t0[i] - self.t0_[b]) / self.p_[b]) % 1.0
            g_phase[i] = min(ph, 1 - ph)
            lb = self.lab_[b]
            if lb is not None and dv.min() < 1e-4 and g_phase[i] < 0.05:
                for c in self.classes_:
                    gplab[c][i] = float(str(lb) == c)
        best = np.full(n, np.nan); sep = np.full(n, np.nan); dmag = np.full(n, np.nan)
        nmatch = np.zeros(n)
        plab = {c: np.full(n, np.nan) for c in self.classes_}
        pos = np.c_[np.nan_to_num(dec), np.nan_to_num(ra)]
        r = np.radians(self.radius_arcmin / 60.0)
        ind, dist = self.tree_.query_radius(pos, r=r, return_distance=True)
        for i in range(n):
            if not (np.isfinite(p[i]) and p[i] > 0 and np.isfinite(ra[i])):
                continue
            j = ind[i]
            keep = self.key_[j] != key[i]
            j = j[keep]
            if len(j) == 0:
                continue
            dd = np.degrees(dist[i][keep]) * 60.0
            lr = np.log(p[i] / self.p_[j])
            dev = np.min(np.abs(lr[:, None] - self.ratios[None, :]), axis=1)
            b = np.argmin(dev)
            best[i] = np.log10(dev[b] + 1e-7)
            sep[i] = dd[b]
            dmag[i] = mag[i] - self.mag_[j[b]]
            lb = self.lab_[j[b]]
            if lb is not None and dev[b] < 1e-3:
                for c in self.classes_:
                    plab[c][i] = float(str(lb) == c)
            pb = max(p[i], self.p_[j[b]])
            ph = ((t0[i] - self.t0_[j[b]]) / pb) % 1.0
            phase[i] = min(ph, 1 - ph)
            nmatch[i] = np.sum((dev < 1e-4) & (dd < 10.0))
        X = X.copy()
        X["eph_logdev"] = best
        X["eph_sep"] = sep
        X["eph_dmag"] = dmag
        X["eph_nmatch"] = nmatch
        X["eph_phase"] = phase
        for c in self.classes_:
            X["eph_partner_" + c.replace(" ", "_")] = plab[c]
        X["geph_logdev"] = g_dev
        X["geph_sep"] = g_sep
        X["geph_phase"] = g_phase
        for c in self.classes_:
            X["geph_partner_" + c.replace(" ", "_")] = gplab[c]
        return X


pipeline = Pipeline([
    ("quarters", QuarterBits()),
    ("siblings", SiblingLabels()),
    ("ephemeris", EphemerisMatch()),
    ("model", get_model(
        "tabpfn",
        categorical_features=["koi_count", "koi_tce_plnt_num"],
    )),
])

evaluate(
    pipeline,
    data_path="train.csv",
    target="target",
    task="classification",
    metric="log_loss",
    experiment_name="global_partner_label",
    description="On 014: add label of field-wide nearest-period partner (other star, training row) when log-period dev < 1e-4 and epoch phase offset < 0.05.",
    based_on="014_ephem_partner_label",
    single_fold=True,
    n_repeats=1,
    n_splits=8,
    timeout=1800,
)
