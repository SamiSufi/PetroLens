import io,json
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from engine import ALIASES,demo,interpret,intervals,reference_metrics,classification_metrics
st.set_page_config(page_title='PetroLens | Subsurface Intelligence',layout='wide',page_icon='◈')
st.markdown('''<style>
:root{--pl-base:#f7f8fa;--pl-panel:#ffffff;--pl-card:#ffffff;--pl-border:#d2dbe3;--pl-text:#20303b;--pl-muted:#526372;--pl-accent:#087b72}
[data-testid=stAppViewContainer]{background:#f7f8fa;color:var(--pl-text)}
[data-testid=stMain]{background:transparent}
[data-testid=stHeader]{background:#ffffff;border-bottom:1px solid #e0e5ea}
[data-testid=stSidebar]{background:#eef1f4;border-right:1px solid #d2dbe3;color:var(--pl-text)}
[data-testid=stSidebar] [data-testid=stSidebarContent]{background:transparent}
.block-container{max-width:1600px;padding-top:2.1rem;padding-bottom:2rem}
[data-testid=stMetric]{border:1px solid var(--pl-border);border-radius:10px;padding:15px;background:#ffffff;box-shadow:0 2px 8px rgba(28,45,60,.05)}
[data-testid=stMetricLabel]{color:var(--pl-muted)}
[data-testid=stMetricValue]{color:var(--pl-text);font-weight:650;font-variant-numeric:tabular-nums}
h1,h2,h3{letter-spacing:-.025em}
[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p,[data-testid=stSidebar] [data-testid=stCaptionContainer] p{color:var(--pl-muted)!important;opacity:1!important}
[data-testid=stSidebar] label{color:var(--pl-text)}
[data-testid=stSidebar] [data-testid=stNumberInput] input{font-variant-numeric:tabular-nums;color:var(--pl-text)}
[data-testid=stSidebar] [data-testid=stFileUploaderDropzone]{background:#ffffff;border:1px dashed #9cabb8;border-radius:10px;color:var(--pl-text)}
[data-testid=stSidebar] [data-testid=stFileUploaderDropzone] small{color:var(--pl-muted)}
[data-testid=stSidebar] [data-baseweb=input],[data-testid=stSidebar] [data-baseweb=select]>div{background:#ffffff;border-color:#ccd6df;color:var(--pl-text)}
[data-testid=stSidebar] [data-testid=stDownloadButton] button{background:#ffffff;border:1px solid #b9c8d3;color:var(--pl-text);border-radius:8px}
[data-testid=stSidebar] [data-testid=stDownloadButton] button:hover{border-color:var(--pl-accent);color:var(--pl-accent)}
[data-testid=stExpander] details{background:var(--pl-panel);border-color:var(--pl-border);border-radius:9px}
[data-testid=stTabs] [role=tablist]{border-bottom:1px solid var(--pl-border)}
.pl-hero{position:relative;overflow:hidden;border:1px solid var(--pl-border);border-radius:12px;padding:23px 25px;margin-bottom:12px;background:#ffffff;box-shadow:0 2px 8px rgba(28,45,60,.05)}
.pl-hero:before{content:"";position:absolute;inset:0 auto 0 0;width:3px;background:var(--pl-accent)}
.pl-kicker{font:600 11px monospace;letter-spacing:.15em;color:var(--pl-accent)}
.pl-hero h1{font-size:clamp(1.75rem,3vw,2.5rem);margin:6px 0;color:var(--pl-text);line-height:1.15}
.pl-hero p{color:var(--pl-muted);max-width:800px;font-size:15px;line-height:1.5;margin:6px 0}
@media(max-width:640px){.pl-hero{padding:17px 18px}}
</style><div class="pl-hero"><div class="pl-kicker">PETROLENS / INTERPRETATION STUDIO · V0.9</div><h1>See what the well logs reveal.</h1><p>Explore reservoir intervals, investigate possible hydrocarbons and follow the evidence from raw measurements to a transparent petrophysical interpretation.</p></div>''',unsafe_allow_html=True)
with st.sidebar:
    st.header('Project settings')
    upload=st.file_uploader('Upload well-log data',type=['las','csv','xlsx'])
    st.caption('LAS, CSV or Excel (.xlsx). Upload only data you are authorized to share with this hosted application.')
    st.download_button('Download sample CSV template',demo().rename(columns={'depth':'DEPT'}).head(481).to_csv(index=False),'petrolens_sample_synthetic.csv','text/csv',help='Synthetic example: DEPT in m, GR in API, RT in ohm-m, RHOB in g/cm³, NPHI as fraction, CALI in inches.')
    st.caption('No upload? Explore a clearly labelled synthetic training well.')
    profile=st.selectbox('Petrophysical calibration profile',['Generic / manual','Volve research calibration'],help='Generic assumptions are not field-validated. The Volve option was fitted on F-1 B and evaluated on F-12 and F-1 A. Do not transfer it to other reservoirs without local validation.')
    volve=profile=='Volve research calibration'
    if volve:
        st.warning('Field-specific research preset: fitted Rw is an effective calibration parameter, not a measured formation-water resistivity. Verify geology, units and formation-specific parameters before use.')
    rw=st.number_input('Formation water resistivity Rw (Ω·m)',.001,10.,.017 if volve else .08,step=.001,format='%.3f',key='rw_'+profile)
    a=st.number_input('Archie a',.1,5.,1.,key='a_'+profile)
    m=st.number_input('Cementation exponent m',.5,5.,2.,key='m_'+profile)
    n=st.number_input('Saturation exponent n',.5,5.,2.,key='n_'+profile)
    clean=st.number_input('Clean GR baseline (API)',0.,300.,12. if volve else 25.,key='clean_'+profile)
    shale=st.number_input('Shale GR baseline (API)',1.,400.,134. if volve else 120.,key='shale_'+profile)
    matrix=st.selectbox('Density matrix (g/cm³)',[2.65,2.71,2.87],format_func=lambda x:{2.65:'Sandstone · 2.65',2.71:'Limestone · 2.71',2.87:'Dolomite · 2.87'}[x],key='matrix_'+profile);fluid=st.number_input('Assumed pore fluid density (g/cm³)',.5,1.5,1.,key='fluid_'+profile)
    phi=st.slider('Minimum porosity',.01,.5,.12);vsh=st.slider('Maximum shale fraction',.05,.8,.35);sw=st.slider('Maximum water saturation',.05,.95,.55);gap=st.slider('Gas-like crossover threshold',.01,.3,.07);bit=st.number_input('Bit size (in)',1.,30.,8.5);tol=st.number_input('Caliper tolerance (in)',.1,10.,1.)
    with st.expander('Advanced saturation & sensitivity'):
        method=st.selectbox('Saturation model',['Archie','Simandoux'],help='Archie for clean formations; simplified Simandoux for conductive shaly sands with calibrated effective porosity and shale resistivity.')
        rsh=st.number_input('Shale resistivity Rsh (Ω·m)',.01,1000.,2.)
        shale_phi=st.slider('Assumed shale-associated porosity',0.,.5,.12,.01)
        rw_spread=st.slider('Rw sensitivity ± fraction',0.,.9,.25,.05)
        phi_spread=st.slider('Porosity sensitivity ± fraction',0.,.1,.02,.01)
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
try:d=interpret(df,rw,a,m,n,clean,shale,matrix,fluid,phi,vsh,sw,gap,bit,tol,method=method,rsh=rsh,shale_phi=shale_phi,rw_spread=rw_spread,phi_spread=phi_spread)
except ValueError as e:st.error(str(e));st.stop()
if len(d)<2:st.error('At least two unique depth samples are required.');st.stop()
ints=intervals(d)
hc=ints.zone.str.contains('HC|Gas-like')
meta=dict(source=source,method=method,profile=profile,samples=int(len(d)),
          hc=float(ints.loc[hc,'sampled thickness'].sum()),
          gas=float(ints.loc[ints.zone=='Gas-like indication','sampled thickness'].sum()),
          reservoir=int(d.reservoir.sum()),qc=int((d.zone=='Insufficient / QC').sum()))
cols=['depth','GR','RT','RHOB','NPHI','VSH','PHI','SW','GAP','zone','BADHOLE','REVIEW_FLAG','SW_LOW','SW_HIGH','SW_CUTOFF_SENSITIVE','MODEL_DISAGREEMENT','SW_OVER100']
indices=np.linspace(0,len(d)-1,min(len(d),2500),dtype=int)
payload=d[cols].iloc[indices].to_json(orient='records')
template=Path(__file__).with_name('scene.html').read_text()
def render_scene(present=False):
    import re
    tokens={'__DATA__':payload,'__UNIT__':json.dumps(unit),'__META__':json.dumps(meta),'__PRESENT__':json.dumps(present)}
    html=template.replace('Sw · Archie','Sw · '+method).replace('Archie water saturation','calculated water saturation')
    return re.sub(r'__DATA__|__UNIT__|__META__|__PRESENT__',lambda match:tokens[match.group(0)].replace('<','\\u003c'),html)
left,right=st.columns([3,2])
with left:
    st.caption('INTERACTIVE WORKSPACE  /  Select fullscreen in the viewer to focus on the well interpretation.')
with right:
    st.download_button('Download recording view (HTML)',render_scene(True),'petrolens_recording.html','text/html',use_container_width=True,help='Open this file in Chrome or Edge and press F11. It contains the active well’s display-sampled interpretation, so share it only if you are authorized to share those data.')
components.html(render_scene(),height=930,scrolling=True)
st.caption('The moving scan and pore-fluid illustration explain the calculated log response; they do not image actual subsurface fluids. Depth is measured depth; thickness is sampled interval length, not true vertical net pay.')
t1,t2,t3,t4=st.tabs(['Interpreted intervals','Curve data & exports','Methodology & limitations','Validation & sensitivity'])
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
    st.markdown('**Transparent rule-based interpretation (not a trained AI model).** Screening using linear gamma-ray shale index, density porosity, selectable Archie or simplified Simandoux saturation and configurable cutoffs. Simandoux requires independently calibrated shale resistivity and effective porosity; the shale correction is only an estimate. Gas-like crossover is a qualitative flag, not proof of gas. Missing logs and large caliper deviations suppress classification. Oil cannot be distinguished reliably from gas using these logs alone; test, core, pressure and fluid data are needed. Archie is not valid for many conductive shaly formations, and density porosity is biased by gas and uncertain matrix/fluid density. No reservoir productivity or commercial pay is established.')
    st.latex(r'V_{sh}=\mathrm{clip}((GR-GR_{clean})/(GR_{shale}-GR_{clean}),0,1)');st.latex(r'\phi_D=(\rho_{ma}-\rho_b)/(\rho_{ma}-\rho_f)');st.latex(r'S_w=(aR_w/(R_t\phi_D^m))^{1/n}')
    st.markdown('Reference: [SLB — Basic Well Log Interpretation](https://www.slb.com/resource-library/oilfield-review/defining-series/defining-log-interpretation). Public LAS data: [Kansas Geological Survey](https://www.kgs.ku.edu/Magellan/Logs/).')

with t4:
    st.subheader('Model assurance')
    st.warning('General field accuracy is not established. The Volve benchmark measures agreement with operator-interpreted curves, not independent laboratory truth. The model remains a screening tool. Parameter sensitivity is not a calibrated confidence interval.')
    st.subheader('Volve benchmark · fixed calibration, held-out wells')
    st.caption('Calibration fitted only to F-1 B: GR clean/shale 12/134 API; effective fitted Rw 0.017 Ω·m; Archie a=1, m=n=2; matrix/fluid density 2.65/1.0 g/cm³. Evaluation uses equivalent equation implementation and valid reference/prediction pairs without excluding QC flags. These historical results are not recomputed for the active upload.')
    bench=pd.DataFrame([
        ['F-1 B','Calibration',2532,5.252,1.873,2015,7.709,1.826,.9852],
        ['F-12','Held-out well',2647,9.162,7.063,2594,10.265,3.832,.9818],
        ['F-1 A','Held-out related well',3165,8.075,3.362,2180,3.762,1.676,.8884],
    ],columns=['Well','Role','Vsh pairs','Vsh MAE before (pp)','Vsh MAE after (pp)','Sw pairs','Sw MAE before (pp)','Sw MAE after (pp)','Sw R² after'])
    st.dataframe(bench,hide_index=True,use_container_width=True)
    st.caption('8,500 depth-matched rows across three wellbores; valid pair counts differ by property. Porosity was not recalibrated. No oil/gas classification accuracy was established. F-1 A is a related wellbore, so F-12 is the stronger independent-well check.')
    st.markdown('[Benchmark method, source files and limitations](https://github.com/SamiSufi/PetroLens/blob/main/BENCHMARK.md)')
    st.caption('Selected model: '+method+' | Porosity track remains density-derived; Simandoux uses estimated effective porosity (density porosity minus shale-associated porosity).')
    c1,c2,c3=st.columns(3)
    c1.metric('Cutoff-sensitive samples',int((d.reservoir & d.SW_CUTOFF_SENSITIVE).sum()))
    c2.metric('Saturation model disagreements',int((d.reservoir & d.MODEL_DISAGREEMENT).sum()))
    c3.metric('Samples needing review',int(d.REVIEW_FLAG.sum()))
    st.caption('The sensitivity envelope varies Rw and estimated porosity only. Other uncertainties are not quantified. Over-100% saturation solutions are flagged, not silently treated as reliable.')
    st.line_chart(d.set_index('depth')[['SW_ARCHIE','SW_SIMANDOUX','SW_LOW','SW_HIGH']])
    st.latex(r'\frac{1}{R_t}=\frac{\phi_e^m S_w^n}{aR_w}+\frac{V_{sh}S_w}{R_{sh}}')
    st.caption('Simplified Simandoux conductivity form; nonlinear root solved on [0,1]. Parameters must be calibrated for the formation. See AAPG standard interpretation and Kansas Geological Survey PfEFFER documentation.')
    st.subheader('Independent reference comparison')
    st.markdown('Candidate field benchmark: [Equinor Volve open dataset](https://www.equinor.com/energy/volve-data-sharing). Download compatible raw and independently interpreted curves, respecting the licence. The fixed three-well benchmark is documented above. No field data are bundled.')
    st.download_button('Download reference CSV format', 'depth,PHI_REF,PHIE_REF,VSH_REF,SW_REF,PAY_REF,GAS_REF\n', 'petrolens_reference_template.csv','text/csv')
    ref=st.file_uploader('Upload depth-aligned reference CSV',type=['csv'],key='reference')
    st.caption('Required: depth in the active well unit. Optional columns: PHI_REF (total/density-compatible porosity), PHIE_REF (effective porosity), VSH_REF, SW_REF (fraction, same saturation definition), PAY_REF and GAS_REF (independent binary labels, 1/0). Use matching well, datum, units and definitions. Do not use PetroLens predictions as references.')
    if ref is not None:
        try:
            rr=pd.read_csv(io.BytesIO(ref.getvalue()));rr.columns=[str(k).strip().upper() for k in rr.columns]
            if 'DEPTH' not in rr or not rr.columns.is_unique:raise ValueError('Required unique column DEPTH is missing or duplicate headers exist.')
            rr=rr.rename(columns={'DEPTH':'depth'})
            rr=rr.apply(pd.to_numeric,errors='coerce').replace([-999.25,-9999,np.inf,-np.inf],np.nan)
            rr=rr.dropna(subset=['depth']).sort_values('depth')
            rr['depth']=rr.depth.astype(float)
            if rr.empty:raise ValueError('No numeric reference depths.')
            if rr.depth.duplicated().any():raise ValueError('Reference depths must be unique.')
            tol_ref=st.number_input('Maximum depth-match tolerance ('+unit+')',min_value=0.,value=float(np.median(np.diff(d.depth)))/2,format='%.4f')
            if st.checkbox('Reference is independent, same well, datum, units and property definitions',key='confirm_reference'):
                pred=d.copy();pred['depth']=pred.depth.astype(float);pred['matched_depth']=pred.depth
                pred['PAY_PRED']=np.where(pred.zone.eq('Insufficient / QC')|pred.REVIEW_FLAG,np.nan,pred.pay.astype(float))
                pred['GAS_PRED']=np.where(pred.zone.eq('Insufficient / QC')|pred.REVIEW_FLAG|pred.GAP.isna(),np.nan,pred.zone.eq('Gas-like indication').astype(float))
                cols=['depth','matched_depth','PHI','PHIE_EST','VSH','SW','SW_ARCHIE','SW_SIMANDOUX','PAY_PRED','GAS_PRED','REVIEW_FLAG']
                refs=['PHI_REF','PHIE_REF','VSH_REF','SW_REF','PAY_REF','GAS_REF']
                aligned=pd.merge_asof(rr[['depth']+[k for k in refs if k in rr]],pred[cols].sort_values('depth'),on='depth',direction='nearest',tolerance=tol_ref)
                st.write(f'Matched {aligned.matched_depth.notna().sum():,} / {len(rr):,} reference samples.')
                reg=[]
                for p,r in [('PHI','PHI_REF'),('PHIE_EST','PHIE_REF'),('VSH','VSH_REF'),('SW','SW_REF'),('SW_ARCHIE','SW_REF'),('SW_SIMANDOUX','SW_REF')]:
                    if r in aligned:
                        reference_count=int(aligned[r].between(0,1).sum())
                        for subset,values in [('All matched',aligned[p]),('Unflagged',aligned[p].where(aligned.REVIEW_FLAG.eq(False)))]:
                            row=reference_metrics(values,aligned[r]);reg.append(dict(Property=p,Subset=subset,Reference_samples=reference_count,Coverage=row['N']/reference_count if reference_count else np.nan,**row))
                if reg:st.dataframe(pd.DataFrame(reg),hide_index=True,use_container_width=True)
                binary=[]
                for p,r in [('PAY_PRED','PAY_REF'),('GAS_PRED','GAS_REF')]:
                    if r in aligned:
                        row=classification_metrics(aligned[p],aligned[r]);label_count=int(aligned[r].isin([0,1]).sum());binary.append(dict(Target=p,Reference_labels=label_count,Coverage=row['N']/label_count if label_count else np.nan,**row))
                if binary:st.dataframe(pd.DataFrame(binary),hide_index=True,use_container_width=True)
                st.caption('MAE/RMSE/bias in percentage points. Both all matched and unflagged regression results are reported with reference coverage. Classification rates are fractions, conditional on non-abstaining predictions; coverage includes unmatched and abstained reference labels in the denominator. Samples are not independent wells. For generalization, hold out entire wells and freeze parameters before validation.')
                st.download_button('Export aligned benchmark CSV',aligned.to_csv(index=False),'petrolens_reference_comparison.csv')
        except Exception as exc:st.error('Reference comparison failed: '+str(exc))
