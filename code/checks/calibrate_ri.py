import importlib.util, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
E = Path(sys.argv[1]); n = int(sys.argv[2]); draws = int(sys.argv[3])
spec = importlib.util.spec_from_file_location("m14", E / "code/14_prereg_tests.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
res = []
for seed in range(100, 100 + n):
    p = m.country_month(m.cases_synthetic(seed)); base = m.treatments(p, E / "data")
    rows = []; m.h2(base, "", rows, E / "data", None, draws)
    res.append({"seed": seed, "H2a_cl": rows[0]["p"], "H2a_ri": rows[0]["p_ri"], "H2b_cl": rows[1]["p"], "H2b_ri": rows[1]["p_ri"]})
    print(res[-1], flush=True)
d = pd.DataFrame(res)
print("\nRejection rate at 0.05:"); print((d.drop(columns="seed") < 0.05).mean().round(3).to_string())
