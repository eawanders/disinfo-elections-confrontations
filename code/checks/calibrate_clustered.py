import importlib.util, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd, pyfixest as pf
from scipy import stats
warnings.filterwarnings("ignore")
E = Path(sys.argv[1]); n = int(sys.argv[2])
spec = importlib.util.spec_from_file_location("m14", E / "code/14_prereg_tests.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
res = []
for seed in range(n):
    p = m.country_month(m.cases_synthetic(seed))
    base = m.treatments(p, E / "data")
    s = m.m09.design(base, ["conf", "elec"]); s1 = s[s.cases > 0]
    terms = [f"{ev}_{b}" for ev in ("conf", "elec") for b in m.BINS]
    r = {"seed": seed}
    for out in ("shareA", "shareB"):
        f = pf.feols(f"{out} ~ {' + '.join(terms)} | country + month", data=s1, weights="cases", vcov={"CRV1": "country"})
        for t, ref in (("conf_m0", "conf_ref"), ("elec_runup", "elec_ref")):
            e, se = m.contrast(f, t, ref); r[f"{out}_{t}"] = 2 * (1 - stats.norm.cdf(abs(e / se)))
    evs = ["conf_old", "conf_new", "elec_old", "elec_new"]
    s2 = m.m09.design(base, evs); t2 = m.usable(s2, [f"{ev}_{b}" for ev in evs for b in m.BINS])
    f = pf.fepois(f"cases ~ {' + '.join(t2)} | country + month", data=s2, vcov={"CRV1": "country"})
    for t, ref in (("elec_new_runup", "elec_new_ref"), ("conf_new_m0", "conf_new_ref")):
        e, se = m.contrast(f, t, ref); r[f"H2_{t}"] = 1 - stats.norm.cdf(e / se)
    res.append(r); print(seed, flush=True)
d = pd.DataFrame(res).set_index("seed")
print("\nRejection rate at 0.05 (should be about 0.05 under the null):")
print((d < 0.05).mean().round(3).to_string())
