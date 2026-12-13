"""Apply the precommitted promotion gates to archived base results."""
import json
from pathlib import Path
import pandas as pd

root=Path("results")
selection=json.loads((root/"selection.json").read_text())
winner=selection["winner"]
sample=pd.read_csv(root/"summary.csv").query("period=='holdout' and delay==0").set_index(["bp","name"])
bounds=pd.read_csv(root/"diagnostic_bootstrap.csv").set_index("comparator")
gates={"development_drawdown": winner in selection["eligible"],
       "holdout_drawdown": bool(sample.loc[(5,winner),"mdd"] <= .45)}
for name in ("QQQ","MATCH"):
    for bp in (5,25):
        gates[f"beats_{name}_{bp}bp"]=bool(sample.loc[(bp,winner),"cagr"] > sample.loc[(bp,name),"cagr"])
    gates[f"positive_lower_bound_{name}"]=bool(bounds.loc[name,"lower_95"]>0)
(root/"verdict.json").write_text(json.dumps({"winner":winner,"gates":gates,"promote":all(gates.values())},indent=2)+"\n")
