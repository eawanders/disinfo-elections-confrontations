# Audit on the OLD period only (cases to June 2025). Reads no MCP case.
import importlib.util, sys, warnings, glob
from pathlib import Path
import numpy as np, pandas as pd, pyfixest as pf
warnings.filterwarnings("ignore")
E = Path(sys.argv[1]); D = E / "data"
spec = importlib.util.spec_from_file_location("m14", E / "code/14_prereg_tests.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
hf = m.cases_hf(D); print("HF cases:", len(hf), "last month", hf.month.max())
names = pd.Series([c for l in hf.countries for c in l])
print("country labels containing sample-like names not in COUNTRIES:", sorted(n for n in names.unique() if any(k in n for k in ("Netherlands", "Czech", "UK", "Kingdom", "Britain")) and n not in m.COUNTRIES))
m.END_SAVE = m.END
p = m.country_month(hf[hf.month <= "2025-06"])
old = pd.read_csv(D / "derived/country_month_cases.csv").replace({"country": {"UK": "United Kingdom"}})
j = p[p.month <= "2025-06"].merge(old, on=["country", "month"], how="outer", suffixes=("", "_01"))
print("14 vs 01 counts: rows", len(j), "| cells that differ:", int((j.cases.fillna(-1) != j.cases_01.fillna(-1)).sum()), "| totals", int(j.cases.sum()), int(j.cases_01.sum()))
d = j[j.cases.fillna(-1) != j.cases_01.fillna(-1)]; print(d.groupby("country")[["cases", "cases_01"]].sum().to_string() if len(d) else "")
# Headline replication (sample to June 2025), three treatment versions
pm = pd.read_csv(D / "derived/panel_month.csv"); pm = pm[pm.power == "Russia"]
def fit(q, lab):
    s = m.m09.design(q, ["conf", "elec"]); s = s[s.month <= "2025-06"]
    terms = [f"{ev}_{b}" for ev in ("conf", "elec") for b in m.BINS]
    f = pf.fepois(f"cases ~ {' + '.join(terms)} | country + month", data=s, vcov={"CRV1": "country"})
    out = []
    for t, r in (("elec_runup", "elec_ref"), ("conf_m0", "conf_ref")):
        e, se = m.contrast(f, t, r); out.append(f"{t} {100*np.expm1(e):+.1f}% [{100*np.expm1(e-1.96*se):+.0f}, {100*np.expm1(e+1.96*se):+.0f}]")
    print(f"{lab}: " + " | ".join(out), "| n_conf", int(s.n_conf.sum()), "n_elec", int(s.n_elec.sum()))
fit(pm.rename(columns={"euvs_cases": "cases"}), "A committed panel (old events, no 2026 elections)")
q = m.treatments(p, D); fit(q, "B script 14 (new events, 2026 elections)        ")
print("conf events Jun 2025 (panel vs now):", int(pm[pm.month == "2025-06"].n_conf.sum()), int(q[q.month == "2025-06"].n_conf.sum()))
print("new-period events: conf", int(q.n_conf_new.sum()), "| qualifying elections", int(q.n_elec_new.sum()), "| new country-months", int((q.month >= "2025-07").sum()))
print("countries with a new election:", int((q.groupby("country").n_elec_new.sum() > 0).sum()), "| with a new confrontation:", int((q.groupby("country").n_conf_new.sum() > 0).sum()))
# tag coverage is structural (not the outcome): share of ALL cases with any tag, by year, old period
a = hf.assign(y=hf.month.str[:4], anytag=hf.tags.map(len) > 0)
print("share of cases with any tag, by year:"); print(a.groupby("y").anytag.mean().round(2).to_string())
