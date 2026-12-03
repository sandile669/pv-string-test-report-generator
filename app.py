import hashlib
import os
from pathlib import Path
import fitz
import pandas as pd
import streamlit as st
from extraction import FIELDS,META,page_image,extract_page
from reporting import build_zip,build_report,validate_template,clean

st.set_page_config(page_title='PV String Test Report Generator',page_icon='☀️',layout='wide')
st.title('PV String Test Report Generator')
st.caption('Virginia Solar Project • 30 inverters per block • 21 string records per inverter')
with st.sidebar:
    block=st.number_input('Block number',1,28,9)
    rotation=st.selectbox('Scan rotation (degrees)',[-90,0,90,180])
    key=st.text_input('OpenAI API key',type='password')
    if not key: key=os.environ.get('OPENAI_API_KEY','')
    if not key:
        try: key=st.secrets.get('OPENAI_API_KEY','')
        except Exception: key=''
    model=st.text_input('Vision model','gpt-4.1')
    if not key: st.info('Enter an API key to enable automatic extraction. Manual entry remains available.')
    st.caption('AI extraction sends certificate images to the OpenAI API and incurs separate API charges. Manual entry is available without a key.')
pdf=st.file_uploader('Scanned PDF for one block',type=['pdf'])
upload=st.file_uploader('Excel template (optional: supplied V1 template is included)',type=['xlsx'])
try:
    template=upload.getvalue() if upload else (Path(__file__).parent/'templates/PV_String_Test_Template.xlsx').read_bytes()
    validate_template(template)
except Exception as e: st.error(f'Excel template unavailable or invalid: {e}. Upload the original V1 XLSX or restore the templates folder.'); st.stop()
if not pdf: st.stop()
raw=pdf.getvalue(); token=hashlib.sha256(raw).hexdigest()+str(rotation)+str(block)+hashlib.sha256(template).hexdigest()
try: doc=fitz.open(stream=raw,filetype='pdf')
except Exception as e: st.error(str(e)); st.stop()
if not len(doc): st.error('Empty PDF'); st.stop()
if st.session_state.get('token')!=token:
    st.session_state.token=token; st.session_state.pages={}; st.session_state.zip=None
st.write(f'{len(doc)} PDF pages • 30 expected inverter certificates')
if st.button('Extract all pages',disabled=not bool(key)):
    st.session_state.pages={}; st.session_state.zip=None
    progress=st.progress(0)
    for i,p in enumerate(doc):
        try: d=extract_page(page_image(p,rotation),key,model)
        except Exception as e:
            d={'warnings':[f'Extraction failed: {type(e).__name__}. Check API key, billing, model access and connection.']}
            if type(e).__name__ in ('AuthenticationError','PermissionDeniedError','NotFoundError','RateLimitError','ModuleNotFoundError'):
                st.session_state.pages[i+1]=d
                st.error(d['warnings'][0]); break
        st.session_state.pages[i+1]=d
        progress.progress((i+1)/len(doc),text=f'Page {i+1} of {len(doc)}')
page=st.selectbox('Review source page',range(1,len(doc)+1))
d=st.session_state.pages.get(page,{})
left,right=st.columns([1,1])
with left: st.image(page_image(doc[page-1],rotation),caption=f'Original page {page}')
with right:
    def bounded(v,maximum):
        try: return int(v) if 1<=int(v)<=maximum else 0
        except (ValueError,TypeError): return 0
    for warning in d.get('warnings',[]) or []: st.warning(str(warning))
    with st.form(f'review_{token}_{page}_{hashlib.sha256(str(d).encode()).hexdigest()[:12]}'):
        b=st.number_input('Block read from certificate (0 = unknown)',0,28,bounded(d.get('block'),28))
        inv=st.number_input('Inverter read from certificate (0 = unassigned)',0,30,bounded(d.get('inverter'),30))
        meta={k:st.text_input(k,value=clean((d.get('metadata') or {}).get(k)) or '') for k in META}
        rows={}
        for r in d.get('rows',[]) or []:
            n=bounded(r.get('Record No'),21)
            if n: rows[n]=r
        frame=pd.DataFrame([{ 'Record No':n,**{k:clean(rows.get(n,{}).get(k)) or '' for k in FIELDS}} for n in range(1,22)])
        edited=st.data_editor(frame,hide_index=True,disabled=['Record No'],use_container_width=True)
        approved=st.checkbox('I checked the page identity and all transcribed cells against the scan',value=bool(d.get('reviewed')))
        if st.form_submit_button('Save reviewed page'):
            rr=[r for r in edited.to_dict('records') if any(clean(r.get(k)) for k in FIELDS)]
            st.session_state.pages[page]={'block':b,'inverter':inv,'metadata':meta,'rows':rr,'reviewed':approved,'warnings':[]}
            st.session_state.zip=None; st.rerun()
reports={}; conflicts=[]; unreviewed=[]; summary=[]
for p,d in sorted(st.session_state.pages.items()):
    b=bounded(d.get('block'),28); i=bounded(d.get('inverter'),30)
    if b!=block or not i or not d.get('reviewed'):
        unreviewed.append(p); status='Not reviewed / identity mismatch'
    elif i in reports:
        conflicts.append(i); status='Duplicate inverter'
    else:
        reports[i]={**d,'page':p}; status='Reviewed'
    summary.append({'Page':p,'Block':b,'Inverter':i,'Rows':len(d.get('rows') or []),'Status':status})
st.subheader('Report readiness')
if summary: st.dataframe(summary,hide_index=True)
missing=sorted(set(range(1,31))-set(reports))
st.write(f'{len(reports)} reviewed inverters; missing or unapproved: {missing}')
if conflicts: st.error(f'Duplicate inverter assignments: {conflicts}. Correct before export.')
allow=st.checkbox('Allow blank draft reports for missing/unapproved inverters')
if st.button('Generate 30 Excel reports',disabled=bool(conflicts) or (bool(missing) and not allow)):
    try: st.session_state.zip=build_zip(template,block,reports)
    except Exception as e: st.error(str(e))
if st.session_state.zip:
    st.download_button('Download all 30 Excel reports (.zip)',st.session_state.zip,f'Block_{block:02d}_PV_String_Test_Reports.zip','application/zip')
if reports and not conflicts:
    i=st.selectbox('Individual reviewed report',sorted(reports))
    st.download_button('Download individual Excel report',build_report(template,block,i,reports[i]),f'Block_{block:02d}_INV_{i:02d}.xlsx')
