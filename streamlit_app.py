import io,json
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from engine import ALIASES,demo,interpret,intervals
st.set_page_config(page_title='PetroLens | Subsurface Intelligence',layout='wide',page_icon='◈')
st.markdown('''<style>
:root{--pl-base:#121a23;--pl-panel:#1c2835;--pl-card:#243343;--pl-border:#405265;--pl-text:#f4f7fa;--pl-muted:#c0cedc;--pl-accent:#63e4ce}
[data-testid=stAppViewContainer]{background-color:var(--pl-base);background-image:radial-gradient(ellipse at 80% 0%,rgba(73,105,126,.14),transparent 55%),linear-gradient(180deg,#18232e 0%,#121a23 62%);color:var(--pl-text)}
[data-testid=stMain]{background:transparent}
[data-testid=stHeader]{background:rgba(18,26,35,.94);border-bottom:1px solid rgba(155,180,202,.12)}
[data-testid=stSidebar]{background:linear-gradient(160deg,#273849 0%,#223243 52%,#1b2936 100%);border-right:1px solid #405265}
[data-testid=stSidebar] [data-testid=stSidebarContent]{background:transparent}
.block-container{max-width:1600px;padding-top:2.1rem;padding-bottom:2rem}
[data-testid=stMetric]{border:1px solid var(--pl-border);border-radius:10px;padding:15px;background:linear-gradient(145deg,#293b4c,#202e3c);box-shadow:0 3px 12px rgba(0,0,0,.14)}
[data-testid=stMetricLabel]{color:var(--pl-muted)}
[data-testid=stMetricValue]{color:var(--pl-text);font-weight:650;font-variant-numeric:tabular-nums}
h1,h2,h3{letter-spacing:-.025em}
[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p,[data-testid=stSidebar] [data-testid=stCaptionContainer] p{color:var(--pl-muted)!important;opacity:1!important}
[data-testid=stSidebar] label{color:var(--pl-text)}
[data-testid=stSidebar] [data-testid=stNumberInput] input{font-variant-numeric:tabular-nums}
[data-testid=stSidebar] [data-testid=stFileUploaderDropzone]{background:#15212c;border:1px dashed #64788b;border-radius:10px}
[data-testid=stSidebar] [data-testid=stFileUploaderDropzone] small{color:var(--pl-muted)}
[data-testid=stSidebar] [data-baseweb=input],[data-testid=stSidebar] [data-baseweb=select]>div{background:#15212c;border-color:#4c6175}
[data-testid=stSidebar] [data-testid=stDownloadButton] button{background:#2e4254;border:1px solid #62778b;color:var(--pl-text);border-radius:8px}
[data-testid=stSidebar] [data-testid=stDownloadButton] button:hover{border-color:var(--pl-accent);color:var(--pl-accent)}
[data-testid=stExpander] details{background:var(--pl-panel);border-color:var(--pl-border);border-radius:9px}
[data-testid=stTabs] [role=tablist]{border-bottom:1px solid var(--pl-border)}
.pl-hero{position:relative;overflow:hidden;border:1px solid var(--pl-border);border-radius:12px;padding:23px 25px;margin-bottom:12px;background:radial-gradient(ellipse at 95% 0%,rgba(99,228,206,.08),transparent 48%),linear-gradient(115deg,#243443,#192632);box-shadow:0 4px 14px rgba(0,0,0,.12)}
.pl-hero:before{content:"";position:absolute;inset:0 auto 0 0;width:3px;background:var(--pl-accent)}
.pl-kicker{font:600 11px monospace;letter-spacing:.15em;color:var(--pl-accent)}
.pl-hero h1{font-size:clamp(1.75rem,3vw,2.5rem);margin:6px 0;color:var(--pl-text);line-height:1.15}
.pl-hero p{color:var(--pl-muted);max-width:800px;font-size:15px;line-height:1.5;margin:6px 0}
@media(max-width:640px){.pl-hero{padding:17px 18px}}
</style><div class="pl-hero"><div class="pl-kicker">PETROLENS / INTERPRETATION STUDIO · V0.5</div><h1>See what the well logs reveal.</h1><p>Explore reservoir intervals, investigate possible hydrocarbons and follow the evidence from raw measurements to a transparent petrophysical interpretation.</p></div>''',unsafe_allow_html=True)
with st.sidebar:
    st.header('Project settings')
    upload=st.file_uploader('Upload well-log data',type=['las','csv','xlsx'])
    st.caption('LAS, CSV or Excel (.xlsx). Upload only data you are authorized to share with this hosted application.')
    st.download_button('Download sample CSV template',demo().rename(columns={'depth':'DEPT'}).head(481).to_csv(index=False),'petrolens_sample_synthetic.csv','text/csv',help='Synthetic example: DEPT in m, GR in API, RT in ohm-m, RHOB in g/cm³, NPHI as fraction, CALI in inches.')
    st.caption('No upload? Explore a clearly labelled synthetic training well.')
    rw=st.number_input('Formation water resistivity Rw (Ω·m)',.001,10.,.08,format='%.3f');a=st.number_input('Archie a',.1,5.,1.);m=st.number_input('Cementation exponent m',.5,5.,2.);n=st.number_input('Saturation exponent n',.5,5.,2.)
    clean=st.number_input('Clean GR baseline (API)',0.,300.,25.);shale=st.number_input('Shale GR baseline (API)',1.,400.,120.)
    matrix=st.selectbox('Density matrix (g/cm³)',[2.65,2.71,2.87],format_func=lambda x:{2.65:'Sandstone · 2.65',2.71:'Limestone · 2.71',2.87:'Dolomite · 2.87'}[x]);fluid=st.number_input('Assumed pore fluid density (g/cm³)',.5,1.5,1.)
    phi=st.slider('Minimum porosity',.01,.5,.12);vsh=st.slider('Maximum shale fraction',.05,.8,.35);sw=st.slider('Maximum water saturation',.05,.95,.55);gap=st.slider('Gas-like crossover threshold',.01,.3,.07);bit=st.number_input('Bit size (in)',1.,30.,8.5);tol=st.number_input('Caliper tolerance (in)',.1,10.,1.)
unit='m';source='SYNTHETIC TRAINING WELL • NOT FIELD DATA'; df=demo()
if upload:
    try:
        ext=upload.name.rsplit('.',1)[-1].lower()
        source=upload.name
        units={}
        if ext=='las':
            import lasio
            las=lasio.read(io.StringIO(upload.getvalue().decode('utf-8-sig',errors='replace')))
            raw=las.df().reset_index(drop=True)
            raw.insert(0,'__LAS_DEPTH__',las.df().index.to_numpy())
            units={c.mnemonic:c.unit for c in las.curves}
            unit=las.curves[0].unit or 'unknown'
        elif ext=='csv':
            raw=pd.read_csv(io.BytesIO(upload.getvalue()),sep=None,engine='python',encoding='utf-8-sig')
        else:
            book=pd.ExcelFile(io.BytesIO(upload.getvalue()),engine='openpyxl')
            sheet=st.sidebar.selectbox('Excel worksheet',book.sheet_names)
            raw=pd.read_excel(book,sheet_name=sheet)
        raw.columns=[str(c).strip() for c in raw.columns]
        if not raw.columns.is_unique:
            st.error('Column names must be unique. Rename duplicate columns in your file.');st.stop()
        if raw.empty:
            st.error('The selected file or sheet has no data.');st.stop()
        def normalize(v):
            return ''.join(c for c in str(v).upper() if c.isalnum())
        names={normalize(c):c for c in raw.columns}
        def guess(aliases):
            return next((names[normalize(a)] for a in aliases if normalize(a) in names),None)
        with st.expander('Data setup · curve mapping and units',expanded=True):
            st.caption('Verify the column mapping and units. First row of CSV/Excel should contain column names; use one row per measured depth.')
            if ext=='las':
                depth_col='__LAS_DEPTH__'
                if unit.lower() not in ('m','ft','f','feet','meter','metre','meters','metres'):
                    unit=st.selectbox('Confirm measured depth unit',['m','ft'],index=None)
                else:
                    unit='ft' if unit.lower() in ('ft','f','feet') else 'm'
                    st.caption('LAS measured depth unit: '+unit)
            else:
                opts=[None]+list(raw.columns)
                found=guess(['DEPT','DEPTH','MD','MEASURED DEPTH','DEPTH M','DEPTH FT','MD M','MD FT'])
                depth_col=st.selectbox('Measured depth column (required)',opts,index=opts.index(found),format_func=lambda v:v if v is not None else 'Select column')
                unit=st.selectbox('Confirm measured depth unit',['m','ft'],index=None)
            if depth_col is None or unit is None:
                st.info('Choose the measured depth column and confirm the depth unit to continue.');st.stop()
            null=st.number_input('Additional missing-data marker',value=-999.25,format='%.3f')
            def numeric(col):
                return pd.to_numeric(raw[col],errors='coerce').replace([null,-999.25,-9999,np.inf,-np.inf],np.nan)
            df=pd.DataFrame({'depth':numeric(depth_col)})
            extra={'GR':['GAMMA RAY','GR API','GAMMA RAY API'],'RT':['DEEP RESISTIVITY','RT OHMM','RESISTIVITY'],'RHOB':['BULK DENSITY','DENSITY','RHOB GCC','RHOB GCM3'],'NPHI':['NEUTRON POROSITY','NPHI PERCENT','NPHI FRACTION'],'CALI':['CALIPER','CALI IN','CALI MM']}
            required={'GR','RT','RHOB'}
            mapped={}
            for k,aliases in ALIASES.items():
                opts=[None]+[c for c in raw.columns if c!=depth_col]
                found=guess(aliases+extra.get(k,[]))
                if found not in opts:found=None
                sel=st.selectbox(k+(' · required' if k in required else ' · optional'),opts,index=opts.index(found),format_func=lambda v:v if v is not None else 'Not available',key='mapping_'+k)
                if sel is None:continue
                mapped[k]=sel
                arr=numeric(sel)
                u=units.get(sel,'') or ''
                if u:st.caption('Recorded unit: '+u)
                if k=='NPHI':
                    form=st.radio('Neutron porosity units',['Fraction (v/v)','Percent / porosity units'],index=int(u.upper() in ['%','PERC','PU','PCT'] or 'PERCENT' in sel.upper()),horizontal=True)
                    if form.startswith('Percent'):arr=arr/100
                if k=='RHOB':
                    form=st.radio('Bulk density units',['g/cm³','kg/m³'],index=int('KG' in u.upper() or 'KG' in sel.upper()),horizontal=True)
                    if form=='kg/m³':arr=arr/1000
                if k=='CALI':
                    form=st.radio('Caliper units',['in','mm'],index=int(u.upper()=='MM' or 'MM' in sel.upper()),horizontal=True)
                    if form=='mm':arr=arr/25.4
                df[k]=arr
            if not required.issubset(mapped):
                st.warning('Map the required curves: '+', '.join(sorted(required-set(mapped))));st.stop()
            if len(set(mapped.values()))!=len(mapped):
                st.warning('Assign a different source column to each log curve.');st.stop()
            st.caption('GR must be in API and deep resistivity in Ω·m. Confirm neutron and density are on compatible lithology scales. Convert any other units before upload.')
            if not st.checkbox('I have verified curve identities and units',value=False):
                st.info('Confirm mapping and units to run the interpretation.');st.stop()
            st.dataframe(df.head(8),hide_index=True,use_container_width=True)
            st.caption('Input preview after numeric conversion; missing markers are excluded. No synthetic values are added to uploaded data.')
            absent=[k for k in required if not df[k].notna().any()]
            if absent:
                st.error('No usable values in: '+', '.join(sorted(absent)));st.stop()
            if 'NPHI' not in mapped:st.warning('No neutron curve: gas-like crossover detection is unavailable.')
            if 'CALI' not in mapped:st.warning('No caliper curve: borehole quality cannot be checked.')
    except Exception as e:
        st.error(f'Could not read well data: {e}');st.stop()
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
