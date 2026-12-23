# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_toolbox. See the LICENSE and NOTICE files for details.
"""Dibujo que explica cómo genera SMOTE una fila sintética."""
import os
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
CAP = os.environ.get("SALIDA") or os.path.dirname(os.path.abspath(__file__)) + "/cap"
plt.rcParams["font.family"]="Arial"
r=np.random.default_rng(5); A=r.normal([-.3,0],[1.0,.9],(50,2)); B=np.array([[2.2,.2],[2.9,.9],[3.6,.3],[3.3,1.6],[2.4,1.7],[3.9,1.2],[2.9,2.3],[3.0,-.4]])
fig,ax=plt.subplots(1,3,figsize=(10,3.3),sharex=True,sharey=True)
def base(a,t):
    a.scatter(*A.T,s=24,color="#9AA3B2",label="Clase mayoritaria"); a.scatter(*B.T,s=52,color="#5B48C8",label="Clase minoritaria",zorder=3); a.set_title(t,loc="left",fontsize=11,fontweight="bold"); a.set_xticks([]); a.set_yticks([]); [s.set_color("#C9CDD6") for s in a.spines.values()]
base(ax[0],"1. Datos originales"); base(ax[1],"2. Una fila y sus vecinos"); base(ax[2],"3. Datos balanceados")
i=1; v=[0,3,2]
for k in v: ax[1].plot(*zip(B[i],B[k]),color="#E8743B",lw=1.6,zorder=2)
ax[1].scatter(*B[i],s=150,facecolors="none",edgecolors="#E8743B",lw=2,zorder=4); p=B[i]+.5*(B[3]-B[i]); ax[1].scatter(*p,marker="*",s=170,color="#E8743B",zorder=5)
ax[1].annotate("fila sintética",p,xytext=(.2,2.15),fontsize=10,color="#B4501C",arrowprops=dict(arrowstyle="-",color="#B4501C"))
S=[]
for _ in range(42):
    a=r.integers(8); q=np.argsort(((B-B[a])**2).sum(1))[1:4]; S.append(B[a]+r.random()*(B[r.choice(q)]-B[a]))
ax[2].scatter(*np.array(S).T,marker="*",s=50,color="#E8743B",label="Filas sintéticas",zorder=2)
h,l=ax[2].get_legend_handles_labels(); fig.legend(h,l,loc="lower center",ncol=3,frameon=False,fontsize=10); fig.tight_layout(rect=(0,.09,1,1)); fig.savefig(CAP+"/smote_idea.png",dpi=200)
