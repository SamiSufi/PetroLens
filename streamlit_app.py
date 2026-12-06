import io,json
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from engine import ALIASES,demo,interpret,intervals
st.set_page_config(page_title='PetroLens | Subsurface Intelligence',layout='wide',page_icon='◈')
st.markdown('''<style>
.block-container{max-width:1600px;padding-top:2.1rem;padding-bottom:2rem}
[data-testid=stMetric]{border:1px solid #293d52;border-radius:10px;padding:15px;background:#101e2e}
[data-testid=stMetricLabel]{color:#9fb2c7}
h1,h2,h3{letter-spacing:-.035em}
.pl-hero{border-bottom:1px solid #293d52;padding:3px 0 20px;margin-bottom:10px}
.pl-kicker{font:600 11px monospace;letter-spacing:.15em;color:#50d9c4}
.pl-hero h1{font-size:2.5rem;margin:6px 0;color:#edf5ff;line-height:1.15}
.pl-hero p{color:#a8bed0;max-width:800px;font-size:15px;line-height:1.5;margin:6px 0}
</style><div class="pl-hero"><div class="pl-kicker">PETROLENS / INTERPRETATION STUDIO · V0.2</div><h1>See what the well logs reveal.</h1><p>Explore reservoir intervals, investigate possible hydrocarbons and follow the evidence from raw measurements to a transparent petrophysical interpretation.</p></div>''',unsafe_allow_html=True)
with st.sidebar:
    st.header('Project settings')
    upload=st.file_uploader('Upload LAS well log',type=['las','LAS'])
    st.caption('No upload? Explore a clearly labelled synthetic training well.')
    rw=st.number_input('Formation water resistivity Rw (Ω·m)',.001,10.,.08,format='%.3f');a=st.number_input('Archie a',.1,5.,1.);m=st.number_input('Cementation exponent m',.5,5.,2.);n=st.number_input('Saturation exponent n',.5,5.,2.)
    clean=st.number_input('Clean GR baseline (API)',0.,300.,25.);shale=st.number_input('Shale GR baseline (API)',1.,400.,120.)
    matrix=st.selectbox('Density matrix (g/cm³)',[2.65,2.71,2.87],format_func=lambda x:{2.65:'Sandstone · 2.65',2.71:'Limestone · 2.71',2.87:'Dolomite · 2.87'}[x]);fluid=st.number_input('Assumed pore fluid density (g/cm³)',.5,1.5,1.)
    phi=st.slider('Minimum porosity',.01,.5,.12);vsh=st.slider('Maximum shale fraction',.05,.8,.35);sw=st.slider('Maximum water saturation',.05,.95,.55);gap=st.slider('Gas-like crossover threshold',.01,.3,.07);bit=st.number_input('Bit size (in)',1.,30.,8.5);tol=st.number_input('Caliper tolerance (in)',.1,10.,1.)
unit='m';source='SYNTHETIC TRAINING WELL • NOT FIELD DATA'; df=demo()
if upload:
    import lasio
    try:
        las=lasio.read(io.StringIO(upload.getvalue().decode('utf-8-sig',errors='replace'))); raw=las.df(); unit=las.curves[0].unit or 'LAS depth unit';source=upload.name
        df=pd.DataFrame({'depth':raw.index.to_numpy()}); names={str(c).upper():c for c in raw.columns};
        with st.expander('Curve mapping and units',expanded=True):
            st.caption('Verify curve identity and units before interpretation. Neutron must be on a compatible matrix scale.')
            for k, aliases in ALIASES.items():
                opts=['Not available']+list(raw.columns); found=next((names[x] for x in aliases if x in names),'Not available');sel=st.selectbox(k,opts,index=opts.index(found));
                if sel!='Not available':
                    arr=pd.to_numeric(raw[sel],errors='coerce').to_numpy(); u=next((c.unit for c in las.curves if c.mnemonic==sel),'');st.caption(f'{sel}: {u or "unknown unit"}')
                    if k=='NPHI' and st.checkbox('Neutron in percent (divide by 100)',value=u.upper() in ['%','PERC','PU','PCT']):arr=arr/100
                    if k=='RHOB' and st.checkbox('Density in kg/m³ (divide by 1000)',value='KG' in u.upper()):arr=arr/1000
                    if k=='CALI' and st.checkbox('Caliper in mm (divide by 25.4)',value=u.upper()=='MM'):arr=arr/25.4
                    df[k]=arr
            st.caption('GR: API • RT: Ω·m • RHOB: g/cm³ • NPHI: fraction • CALI: inches. Other units must be converted before upload.')
    except Exception as e:st.error(f'LAS read failed: {e}');st.stop()
df=df[np.isfinite(df.depth)]
if len(df)<2:st.error('At least two depth samples are required.');st.stop()
try:d=interpret(df,rw,a,m,n,clean,shale,matrix,fluid,phi,vsh,sw,gap,bit,tol)
except ValueError as e:st.error(str(e));st.stop()
if len(d)<2:st.error('At least two unique depth samples are required.');st.stop()
st.caption(f'ACTIVE WELL  /  {source}  ·  MD {d.depth.min():,.1f}–{d.depth.max():,.1f} {unit}  ·  {len(d):,} samples')
ints=intervals(d);hc=ints.zone.str.contains('HC|Gas-like');r=st.columns(4);r[0].metric('Hydrocarbon indication',f"{ints.loc[hc,'sampled thickness'].sum():.1f} {unit}");r[1].metric('Gas-like indication',f"{ints.loc[ints.zone=='Gas-like indication','sampled thickness'].sum():.1f} {unit}");r[2].metric('Reservoir samples',f'{d.reservoir.sum():,}');r[3].metric('QC / missing samples',f"{(d.zone=='Insufficient / QC').sum():,}")
cols=['depth','GR','RT','RHOB','NPHI','VSH','PHI','SW','GAP','zone','BADHOLE']; indices=np.linspace(0,len(d)-1,min(len(d),2500),dtype=int); payload=d[cols].iloc[indices].to_json(orient='records'); html=Path(__file__).with_name('scene.html').read_text(); html=html.replace('__DATA__',payload.replace('<','\\u003c')).replace('__UNIT__',json.dumps(unit).replace('<','\\u003c'));components.html(html,height=860,scrolling=True)
st.caption('The moving scan and pore-fluid illustration explain the calculated log response; they do not image actual subsurface fluids. Depth is measured depth; thickness is sampled interval length, not true vertical net pay.')
t1,t2,t3=st.tabs(['Interpreted intervals','Curve data & exports','Methodology & limitations'])
with t1:
    st.subheader('Prospect register')
    prospects=ints.loc[hc].sort_values('sampled thickness',ascending=False)
    st.caption('Intervals meeting the configured screening cutoffs, ranked by sampled thickness. This is not a ranking of commercial productivity.')
    st.dataframe(prospects,hide_index=True,use_container_width=True)
    with st.expander('All interpreted intervals'):
        st.dataframe(ints,hide_index=True,use_container_width=True)
    st.download_button('Download intervals CSV',ints.to_csv(index=False),'petrolens_intervals.csv')
with t2:st.dataframe(d,hide_index=True,use_container_width=True);st.download_button('Download full interpretation CSV',d.to_csv(index=False),'petrolens_interpretation.csv')
with t3:
    st.markdown('**Transparent rule-based interpretation (not a trained AI model).** Clean-formation screening using linear gamma-ray shale index, density porosity, Archie saturation and configurable cutoffs. Gas-like crossover is a qualitative flag, not proof of gas. Missing logs and large caliper deviations suppress classification. Oil cannot be distinguished reliably from gas using these logs alone; test, core, pressure and fluid data are needed. Archie is not valid for many conductive shaly formations, and density porosity is biased by gas and uncertain matrix/fluid density. No reservoir productivity or commercial pay is established.')
    st.latex(r'V_{sh}=\mathrm{clip}((GR-GR_{clean})/(GR_{shale}-GR_{clean}),0,1)');st.latex(r'\phi_D=(\rho_{ma}-\rho_b)/(\rho_{ma}-\rho_f)');st.latex(r'S_w=(aR_w/(R_t\phi_D^m))^{1/n}')
    st.markdown('Reference: [SLB — Basic Well Log Interpretation](https://www.slb.com/resource-library/oilfield-review/defining-series/defining-log-interpretation). Public LAS data: [Kansas Geological Survey](https://www.kgs.ku.edu/Magellan/Logs/).')
