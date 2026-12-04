import os, hashlib
from pathlib import Path
import fitz
import streamlit as st
from extraction import page_image, verified_page, GeminiError
from reporting import build_zip, validate_template
st.set_page_config(page_title='PV String Test Report Generator V1.5 – Gemini',layout='wide')
st.title('PV String Test Report Generator V1.5 – Gemini')
st.caption('Automatic extraction, independent verification and 30 Excel reports')
with st.sidebar:
    block=st.number_input('Block number',1,28,9)
    rotation=st.selectbox('Scan rotation (degrees)',[-90,0,90,180])
    key=st.text_input('Google Gemini API key',type='password').strip() or os.environ.get('GEMINI_API_KEY','').strip()
    if not key:
        try: key=str(st.secrets.get('GEMINI_API_KEY','')).strip()
        except Exception: pass
    model=st.text_input('Vision model','gemini-3.1-flash-lite').strip()
    mode=st.radio('Extraction mode',['Economy (one reading)','Double verification'],index=0)
    st.caption('Economy uses one request per page. Double verification uses two or three. Free-tier quotas apply; paid projects may incur charges.')
pdf=st.file_uploader('Scanned PDF for one block',type=['pdf'])
upload=st.file_uploader('Excel template (optional)',type=['xlsx'])
if not pdf: st.stop()
try:
    template=upload.getvalue() if upload else (Path(__file__).parent/'templates/PV_String_Test_Template.xlsx').read_bytes()
    validate_template(template)
    raw=pdf.getvalue(); doc=fitz.open(stream=raw,filetype='pdf')
except Exception as e: st.error(str(e)); st.stop()
token=hashlib.sha256(raw+template).hexdigest()+str(block)+str(rotation)+model+mode
if st.session_state.get('token')!=token:
    st.session_state.token=token; st.session_state.result=None
st.write(f'{len(doc)} scanned pages • 30 expected inverters')
if st.button('Extract, Verify & Generate Reports',disabled=not bool(key),type='primary'):
    st.session_state.result=None
    reports={}; audit=[]; pending=[]; progress=st.progress(0)
    for i,p in enumerate(doc,1):
        try:
            d=verified_page(page_image(p,rotation),key,model,mode)
            d['page']=i
            try: b=int(d['block'])
            except (TypeError,ValueError): b=0
            try: inv=int(d['inverter'])
            except (TypeError,ValueError): inv=0
            if b!=block: d['warnings'].append(f'Block mismatch: source {b}, selected {block}')
            if not 1<=inv<=30 or inv in reports:
                d['warnings'].append(f'Invalid or duplicate inverter identity: {inv}; assignment requires verification')
                pending.append(d); continue
            reports[inv]=d
            audit.append({'Page':i,'Inverter':inv,'Status':'Flagged' if d['warnings'] else 'AI agreement','Details':'; '.join(d['warnings'])})
        except Exception as e:
            if isinstance(e,GeminiError):
                st.error(f'{e}: extraction interrupted at page {i}. Partial results will be exported.'); audit.append({'Page':i,'Inverter':None,'Status':'Interrupted','Details':str(e)}); break
            audit.append({'Page':i,'Inverter':None,'Status':'Extraction failed','Details':type(e).__name__})
        finally: progress.progress(i/len(doc),text=f'Processed page {i}/{len(doc)}')
    # Preserve questionable pages separately, rather than silently assigning to the wrong inverter.
    for d in pending:
        audit.append({'Page':d['page'],'Inverter':d['inverter'],'Status':'Unassigned source – extra workbook','Details':'; '.join(d['warnings'])})
    for inv in range(1,31):
        if inv not in reports: audit.append({'Page':None,'Inverter':inv,'Status':'Blank draft','Details':'No identifiable source certificate'})
    st.session_state.result=(build_zip(template,block,reports,audit,pending),audit,len(reports))
if st.session_state.result:
    archive,audit,count=st.session_state.result
    st.success(f'30 reports generated: {count} populated, {30-count} blank drafts.')
    st.download_button('Download all 30 reports + verification log',archive,f'Block_{block:02d}_PV_String_Test_Reports.zip','application/zip')
    st.dataframe(audit,hide_index=True)
    st.caption('Best-effort readings are populated despite disagreements; unassigned pages are included separately. All reports remain drafts; no manual approval is required to export.')
