"""
Export the image-relevance bundle so the server can run it WITHOUT xgboost.

Why: the server also runs torch (CLIP/BLIP/T5). torch and xgboost each bring
their own OpenMP runtime; once torch has computed something, un-pickling or
running an xgboost model in the same process hangs forever (analysis stuck at
"Checking grammar & content"). functions/xgb_numpy.py runs the same trees
with numpy only, from the model's JSON file.

Writes next to the bundle (default brain/ml/models/image_rel_v1.joblib):
  image_rel_v1_xgb.json     the XGBoost trees (xgboost's own JSON format)
  image_rel_v1_meta.joblib  the bundle without the xgboost object
and checks that numpy and xgboost give the same probabilities.

Run once after (re)training, in a plain process (no torch imported):
  cd backend && python3.11 scripts/export_image_rel_model.py [path/to/bundle.joblib]
"""

import sys
from pathlib import Path

import joblib
import numpy as np

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from functions.xgb_numpy import NumpyXGBClassifier  # noqa: E402


def main() -> None:
    bundle_path = Path(
        sys.argv[1] if len(sys.argv) > 1
        else BACKEND.parent / "brain" / "ml" / "models" / "image_rel_v1.joblib"
    )
    json_path = bundle_path.with_name(bundle_path.stem + "_xgb.json")
    meta_path = bundle_path.with_name(bundle_path.stem + "_meta.joblib")

    bundle = joblib.load(bundle_path)
    model = bundle["model"]
    model.get_booster().save_model(str(json_path))
    meta = {k: v for k, v in bundle.items() if k != "model"}
    joblib.dump(meta, meta_path)

    # same probabilities? (random features in the range of the real ones + NaNs)
    rng = np.random.default_rng(0)
    n_feat = len(bundle["features"])
    X = rng.uniform(-0.2, 1.2, size=(2000, n_feat)).astype(np.float32)
    X[:, 5:7] *= 60          # length-like features
    X[rng.random(X.shape) < 0.05] = np.nan
    want = model.predict_proba(X)[:, 1]
    got = NumpyXGBClassifier(json_path).predict_proba(X)[:, 1]
    diff = float(np.max(np.abs(want - got)))
    print(f"wrote {json_path.name} and {meta_path.name}; max |numpy - xgboost| = {diff:.2e}")
    if diff > 1e-5:
        json_path.unlink()
        meta_path.unlink()
        raise SystemExit("numpy predictions differ from xgboost — export removed")


if __name__ == "__main__":
    main()
