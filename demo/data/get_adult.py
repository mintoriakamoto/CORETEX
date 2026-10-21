# Copyright (c) 2026 Jonathan Cook. Rebuild /tmp/adult.pkl (OpenML "adult", version 2) used by
# demo/realtask, demo/bench_fix and demo/h12. Prints a content hash to compare against EXPECTED.
import hashlib, pickle, sys
import pandas as pd
from sklearn.datasets import fetch_openml

EXPECTED = "7ef1afc03da029edd2ba1280327d016cf922c8bb15e6218a9a816cc9e2e4b919"  # hash of the file the 2026-10-21 results used

def content_hash(df):
    return hashlib.sha256(pd.util.hash_pandas_object(df.astype(str), index=True).values.tobytes()).hexdigest()

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/adult.pkl"
    df = fetch_openml("adult", version=2, as_frame=True).frame
    pickle.dump(df, open(out, "wb"))
    h = content_hash(df)
    print("rows", len(df), "cols", df.shape[1], "sha256", h, "MATCH" if h == EXPECTED else "MISMATCH")
    sys.exit(0 if h == EXPECTED else 1)
