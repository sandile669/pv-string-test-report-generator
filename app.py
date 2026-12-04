import os, hashlib
from pathlib import Path
import fitz
import streamlit as st
from extraction import page_image, verified_page
from reporting import build_zip, validate_template
st.set_page_config(page_title='PV String Test Report Generator V1.3',layout='wide')
st.title('PV String Test Report Generator V1.3')
st.caption('Automatic extraction, independent verification and 30 Excel reports')
with st.sidebar:
    block=st.number_input('Block number',1,28,9)
    rotation=st.selectbox('Scan rotation (degrees)',[-90,0,90,180])
    key=st.text_input('OpenAI API key',type='password').strip() or os.environ.get('OPENAI_API_KEY','').strip()
    if not key:
        try: key=str(st.secrets.get('OPENAI_API_KEY','')).strip()
        except Exception: pass
    model=st.text_input('Vision model','gpt-4.1').strip()
    st.caption('Two AI requests per page, a third when needed. API charges apply. Automated agreement is not engineering acceptance.')
pdf=st.file_uploader('Scanned PDF for one block',type=['pdf'])
upload=st.file_uploader('Excel template (optional)',type=['xlsx'])
if not pdf: st.stop()
try:
    template=upload.getvalue() if upload else (Path(__file__).parent/'templates/PV_String_Test_Template.xlsx').read_bytes()
    validate_template(template)
    raw=pdf.getvalue(); doc=fitz.open(stream=raw,filetype='pdf')
except Exception as e: st.error(str(e)); st.stop()
token=hashlib.sha256(raw+template).hexdigest()+str(block)+str(rotation)+model
if st.session_state.get('token')!=token:
    st.session_state.token=token; st.session_state.result=None
st.write(f'{len(doc)} scanned pages • 30 expected inverters')
if st.button('Extract, Verify & Generate Reports',disabled=not bool(key),type='primary'):
    st.session_state.result=None
    reports={}; audit=[]; duplicates=set(); progress=st.progress(0)
    for i,p in enumerate(doc,1):
        try:
            d=verified_page(page_image(p,rotation),key,model)
            d['page']=i
            try: b=int(d['block']); inv=int(d['inverter'])
            except (TypeError,ValueError): b=inv=0
            if b!=block or not 1<=inv<=30:
                audit.append({'Page':i,'Inverter':inv,'Status':'Identity mismatch / unreadable','Details':str(d['warnings'])}); continue
            if inv in reports or inv in duplicates:
                duplicates.add(inv); reports.pop(inv,None)
                audit.append({'Page':i,'Inverter':inv,'Status':'Duplicate – withheld','Details':'Conflicting source pages'}); continue
            reports[inv]=d
            audit.append({'Page':i,'Inverter':inv,'Status':'Flagged' if d['warnings'] else 'AI agreement','Details':'; '.join(d['warnings'])})
        except Exception as e:
            if type(e).__name__ in ('AuthenticationError','PermissionDeniedError','NotFoundError','RateLimitError','APIConnectionError','APITimeoutError'):
                st.error(f'{type(e).__name__}: extraction stopped. Check API key, model, credit or connection.'); st.stop()
            audit.append({'Page':i,'Inverter':None,'Status':'Extraction failed','Details':type(e).__name__})
        finally: progress.progress(i/len(doc),text=f'Processed page {i}/{len(doc)}')
    for inv in range(1,31):
        if inv not in reports: audit.append({'Page':None,'Inverter':inv,'Status':'Blank draft','Details':'Duplicate source' if inv in duplicates else 'No verified source assignment'})
    st.session_state.result=(build_zip(template,block,reports,audit),audit,len(reports))
if st.session_state.result:
    archive,audit,count=st.session_state.result
    st.success(f'30 reports generated: {count} populated, {30-count} blank drafts.')
    st.download_button('Download all 30 reports + verification log',archive,f'Block_{block:02d}_PV_String_Test_Reports.zip','application/zip')
    st.dataframe(audit,hide_index=True)
    st.caption('Flagged readings and missing certificates remain drafts; no manual approval is required to export.')
