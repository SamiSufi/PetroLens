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

def saturation(rt, phi, vsh, rw, a, m, n, method='Archie', rsh=2.0):
    """Archie or simplified Simandoux; fractions, resistivity in ohm-m.
    Simandoux requires effective porosity and representative shale resistivity.
    Return clipped saturation and flag where conductivity exceeds Sw=1 limit.
    """
    rt,phi,vsh=np.broadcast_arrays(np.asarray(rt,float),np.asarray(phi,float),np.asarray(vsh,float))
    if min(rw,a,m,n,rsh)<=0: raise ValueError('Electrical parameters must be positive')
    valid=np.isfinite(rt)&np.isfinite(phi)&np.isfinite(vsh)&(rt>0)&(phi>0)&(phi<=.65)&(vsh>=0)&(vsh<=1)
    A=np.where(valid,phi,1)**m/(a*rw)
    B=np.where(valid,vsh,0)/rsh if method=='Simandoux' else np.zeros_like(A)
    C=1/np.where(valid,rt,1)
    lo=np.zeros_like(A); hi=np.ones_like(A)
    for _ in range(42):
        mid=(lo+hi)/2
        low=A*mid**n+B*mid<C
        lo=np.where(low,mid,lo);hi=np.where(low,hi,mid)
    result=np.where(valid,(lo+hi)/2,np.nan)
    return result,valid&(C>A+B+1e-10)

def reference_metrics(pred,ref):
    """Fractional quantities; errors are percentage points, not percent accuracy."""
    x=np.asarray(pred,float);y=np.asarray(ref,float)
    ok=np.isfinite(x)&np.isfinite(y)&(x>=0)&(x<=1)&(y>=0)&(y<=1)
    x=x[ok];y=y[ok];e=x-y
    if not len(e):return dict(N=0,MAE_pp=np.nan,RMSE_pp=np.nan,Bias_pp=np.nan,R2=np.nan)
    den=np.sum((y-y.mean())**2)
    return dict(N=len(e),MAE_pp=100*np.mean(abs(e)),RMSE_pp=100*np.sqrt(np.mean(e**2)),Bias_pp=100*np.mean(e),R2=1-np.sum(e**2)/den if den>0 else np.nan)

def classification_metrics(pred,ref):
    x=np.asarray(pred,float);y=np.asarray(ref,float)
    valid=np.isin(x,[0,1])&np.isin(y,[0,1]);x=x[valid];y=y[valid]
    tp=int(np.sum((x==1)&(y==1)));tn=int(np.sum((x==0)&(y==0)));fp=int(np.sum((x==1)&(y==0)));fn=int(np.sum((x==0)&(y==1)))
    div=lambda a,b:a/b if b else np.nan
    return dict(N=len(x),TP=tp,TN=tn,FP=fp,FN=fn,Accuracy=div(tp+tn,len(x)),Precision=div(tp,tp+fp),Recall=div(tp,tp+fn),Specificity=div(tn,tn+fp),F1=div(2*tp,2*tp+fp+fn))

def interpret(df,rw=.08,a=1,m=2,n=2,gr_clean=25,gr_shale=120,matrix=2.65,fluid=1,phi_min=.12,vsh_max=.35,sw_max=.55,gas_gap=.07,bit=8.5,cal_tol=1,method='Archie',rsh=2.0,shale_phi=.12,rw_spread=.25,phi_spread=.02):
    if gr_shale<=gr_clean or matrix<=fluid or min(rw,a,m,n)<=0: raise ValueError('Invalid interpretation constants')
    d=df.copy().sort_values('depth').drop_duplicates('depth'); d=d.replace([np.inf,-np.inf],np.nan)
    for k in ALIASES:
        if k not in d:d[k]=np.nan
    gr,rt,rho,neu,cal=[d[k] for k in ALIASES]
    d['VSH']=((gr-gr_clean)/(gr_shale-gr_clean)).clip(0,1)
    d['PHID']=((matrix-rho)/(matrix-fluid)).where(rho.between(1.2,3.3)); d['PHI']=d.PHID.where(d.PHID.between(.001,.65));
    d['PHIE_EST']=(d.PHI-d.VSH*shale_phi).where(lambda p:p.between(.001,.65))
    d['SW_RAW']=(a*rw/(rt.where(rt>0)*d.PHI**m))**(1/n)
    d['SW_ARCHIE'],d['ARCHIE_OVER100']=saturation(rt,d.PHI,d.VSH,rw,a,m,n)
    d['SW_SIMANDOUX'],d['SIMANDOUX_OVER100']=saturation(rt,d.PHIE_EST,d.VSH,rw,a,m,n,'Simandoux',rsh)
    used_phi=d.PHIE_EST if method=='Simandoux' else d.PHI
    d['SW']=d['SW_SIMANDOUX'] if method=='Simandoux' else d['SW_ARCHIE']
    d['SW_OVER100']=d['SIMANDOUX_OVER100'] if method=='Simandoux' else d['ARCHIE_OVER100']
    d['SW_LOW'],_=saturation(rt,(used_phi+phi_spread).clip(upper=.65),d.VSH,rw*(1-rw_spread),a,m,n,method,rsh)
    d['SW_HIGH'],_=saturation(rt,(used_phi-phi_spread).clip(lower=.001),d.VSH,rw*(1+rw_spread),a,m,n,method,rsh)
    d['SW_CUTOFF_SENSITIVE']=(d.SW_LOW<=sw_max)&(d.SW_HIGH>sw_max)
    d['MODEL_DISAGREEMENT']=(d.SW_ARCHIE<=sw_max)!=(d.SW_SIMANDOUX<=sw_max)
    d.loc[d.SW_ARCHIE.isna()|d.SW_SIMANDOUX.isna(),'MODEL_DISAGREEMENT']=False
    d['GAP']=d.PHID-neu.where(neu.between(-.2,.8));d['BADHOLE']=cal.notna() & (abs(cal-bit)>cal_tol)
    valid=d[['VSH','PHI','SW']].notna().all(axis=1)&~d.BADHOLE
    clean=valid&(d.VSH<=vsh_max); reservoir=clean&(d.PHI>=phi_min); pay=reservoir&(d.SW<=sw_max)
    d['zone']='Insufficient / QC';d.loc[valid,'zone']='Non-reservoir';d.loc[reservoir,'zone']='Water-prone';d.loc[pay,'zone']='HC indication';d.loc[pay&(d.GAP>=gas_gap),'zone']='Gas-like indication';
    d.loc[pay&d.GAP.notna()&(d.GAP<gas_gap),'zone']='HC / fluid unresolved'
    d['pay']=pay;d['reservoir']=reservoir
    d['REVIEW_FLAG']=d.SW_CUTOFF_SENSITIVE|d.MODEL_DISAGREEMENT|d.SW_OVER100|d.BADHOLE|~valid
    d['METHOD']=method
    return d

def intervals(d):
    if len(d)<2:return pd.DataFrame(columns=['top','base','sampled thickness','zone'])
    z=d.depth.to_numpy(); step=float(np.median(np.diff(z))); out=[]; start=0; labels=d.zone.to_numpy()
    for i in range(1,len(z)+1):
        if i==len(z) or labels[i]!=labels[start] or z[i]-z[i-1]>step*1.5:
            out.append(dict(top=z[start],base=z[i-1]+step,**{'sampled thickness':(i-start)*step},zone=labels[start]));start=i
    return pd.DataFrame(out)
