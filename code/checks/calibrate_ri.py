"""Rejection rates of the randomisation-inference tests on synthetic null data.
Usage: python -I calibrate_ri.py <repo_dir> <n_datasets> <draws>"""
import importlib.util, sys, warnings
from pathlib import Path
import pandas as pd
warnings.filterwarnings("ignore")
E = Path(sys.argv[1]); n = int(sys.argv[2]); draws = int(sys.argv[3])
spec = importlib.util.spec_from_file_location("m14", E / "code/14_prereg_tests.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.usable = lambda p, terms: [t for t in terms if p[t].abs().sum() > 0]  # quiet
res = []
for seed in range(100, 100 + n):
    p = m.country_month(m.cases_synthetic(seed)); base = m.treatments(p, E / "data")
    r1, r2 = [], []
    m.h1(base, "H1", r1, E / "data", None, draws); m.h2(base, "", r2, E / "data", None, draws)
    a = [r for r in r1 if r["test"] in ("H1 shareA", "H1 shareB")]
    res.append({"H1a_cl": a[0]["p"], "H1a_ri": a[0]["p_ri"], "H1b_cl": a[1]["p"], "H1b_ri": a[1]["p_ri"],
                "H1_any_holm": min(a[0]["p_holm"], a[1]["p_holm"]),
                "H2a_cl": r2[0]["p"], "H2a_ri": r2[0]["p_ri"], "H2b_cl": r2[1]["p"], "H2b_ri": r2[1]["p_ri"]})
    print(seed, flush=True)
print("\nRejection rate at 0.05:"); print((pd.DataFrame(res) < 0.05).mean().round(3).to_string())
