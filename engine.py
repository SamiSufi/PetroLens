import numpy as np
import pandas as pd

ALIASES={'GR':['GR','GAM','GRC','SGR','CGR'],'RT':['RT','RESD','ILD','LLD','RDEP','AT90','RLA5','HDRS'],'RHOB':['RHOB','RHOZ','DEN','ZDEN'],'NPHI':['NPHI','TNPH','NPH','NPOR'],'CALI':['CALI','CAL','HCAL']}

def demo():
    rng=np.random.default_rng(71); z=np.arange(2400,2520.01,.25); n=len(z)
    gr=np.full(n,115.); rt=np.full(n,3.); ph=np.full(n,.09); delta=np.zeros(n)
    for lo,hi,g,r,p,d in [(2411,2430,32,40,.24,.025),(2440,2457,25,95,.27,.14),(2471,2490,34,2.2,.24,.005),(2498,2510,60,15,.19,.02)]:
        m=(z>=lo)&(z<hi);gr[m]=g;rt[m]=r;ph[m]=p;delta[m]=d
    gr+=rng.normal(0,4,n); rt*=np.exp(rng.normal(0,.13,n));ph+=rng.normal(0,.009,n)
    return pd.DataFrame(dict(depth=z,GR=gr,RT=rt,RHOB=2.65-1.65*ph,NPHI=ph-delta+rng.normal(0,.008,n),CALI=np.full(n,8.5)))

def interpret(df,rw=.08,a=1,m=2,n=2,gr_clean=25,gr_shale=120,matrix=2.65,fluid=1,phi_min=.12,vsh_max=.35,sw_max=.55,gas_gap=.07,bit=8.5,cal_tol=1):
    if gr_shale<=gr_clean or matrix<=fluid or min(rw,a,m,n)<=0: raise ValueError('Invalid interpretation constants')
    d=df.copy().sort_values('depth').drop_duplicates('depth'); d=d.replace([np.inf,-np.inf],np.nan)
    for k in ALIASES:
        if k not in d:d[k]=np.nan
    gr,rt,rho,neu,cal=[d[k] for k in ALIASES]
    d['VSH']=((gr-gr_clean)/(gr_shale-gr_clean)).clip(0,1)
    d['PHID']=((matrix-rho)/(matrix-fluid)).where(rho.between(1.2,3.3)); d['PHI']=d.PHID.where(d.PHID.between(.001,.65));
    d['SW_RAW']=(a*rw/(rt.where(rt>0)*d.PHI**m))**(1/n);d['SW']=d.SW_RAW.clip(0,1)
    d['GAP']=d.PHID-neu.where(neu.between(-.2,.8));d['BADHOLE']=cal.notna() & (abs(cal-bit)>cal_tol)
    valid=d[['VSH','PHI','SW']].notna().all(axis=1)&~d.BADHOLE
    clean=valid&(d.VSH<=vsh_max); reservoir=clean&(d.PHI>=phi_min); pay=reservoir&(d.SW<=sw_max)
    d['zone']='Insufficient / QC';d.loc[valid,'zone']='Non-reservoir';d.loc[reservoir,'zone']='Water-prone';d.loc[pay,'zone']='HC indication';d.loc[pay&(d.GAP>=gas_gap),'zone']='Gas-like indication';
    d.loc[pay&d.GAP.notna()&(d.GAP<gas_gap),'zone']='HC / fluid unresolved'
    d['pay']=pay;d['reservoir']=reservoir
    return d

def intervals(d):
    if len(d)<2:return pd.DataFrame(columns=['top','base','sampled thickness','zone'])
    z=d.depth.to_numpy(); step=float(np.median(np.diff(z))); out=[]; start=0; labels=d.zone.to_numpy()
    for i in range(1,len(z)+1):
        if i==len(z) or labels[i]!=labels[start] or z[i]-z[i-1]>step*1.5:
            out.append(dict(top=z[start],base=z[i-1]+step,**{'sampled thickness':(i-start)*step},zone=labels[start]));start=i
    return pd.DataFrame(out)
