import io, zipfile, re, math, csv
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from extraction import FIELDS, META
MAP=dict(zip(META,['G4','L4','G5','G6','G7','G8','L6','L7','L8']))
NUMERIC={1,2,4,5,6,7,8}

def clean(v):
    if v is None or (isinstance(v,float) and math.isnan(v)): return None
    s=str(v).strip(); return s or None

def put(ws, address, value, numeric=False):
    s=clean(value)
    if numeric and s and re.fullmatch(r'[+-]?\d+(?:\.\d+)?',s):
        ws[address]=float(s) if '.' in s else int(s)
    else:
        ws[address]=s
        if s is not None: ws[address].data_type='s'

def validate_template(template):
    w=load_workbook(io.BytesIO(template)); s=w['Sheet1'] if 'Sheet1' in w else w.active
    if s['B9'].value!='Record No.' or s['C9'].value!='String ID' or s['B30'].value!=21:
        raise ValueError('Template must match the supplied V1 layout (B9, C9, B30).')
    return w,s

def build_report(template, block, inverter, data):
    w,s=validate_template(template)
    for k,addr in MAP.items(): put(s,addr,(data or {}).get('metadata',{}).get(k))
    put(s,'L5',f'Block {block} - INV {inverter}')
    for r in range(10,31):
        for c in range(3,14): s.cell(r,c).value=None
    for row in (data or {}).get('rows',[]):
        n=int(row['Record No'])
        if not 1<=n<=21: raise ValueError('Record number outside 1–21')
        for i,k in enumerate(FIELDS):
            cell=s.cell(n+9,i+3); put(s,cell.coordinate,row.get(k),i in NUMERIC)
            if clean(row.get(k)) is None: cell.fill=PatternFill('solid',fgColor='FFF2CC')
    note='SOURCE CERTIFICATE MISSING' if data is None else f"Source PDF page {data['page']}; AI readings: {data.get('reads',1)}."
    put(s,'B31','Note: '+note)
    put(s,'B33','Draft transcription only – verify against original certificate before acceptance.')
    if data and data.get('warnings'):
        a=w.create_sheet('Verification Log'); a.append(['Automated verification flags']);
        for warning in data['warnings']: a.append([str(warning)])
        a.column_dimensions['A'].width=100
    out=io.BytesIO(); w.save(out); return out.getvalue()

def build_zip(template,block,reports,audit=None,pending=()):
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for i in range(1,31): z.writestr(f'Block_{block:02d}_INV_{i:02d}.xlsx',build_report(template,block,i,reports.get(i)))
        for d in pending:
            z.writestr(f'Unassigned/Page_{d["page"]:03d}.xlsx',build_report(template,block,d.get('inverter') or 'UNKNOWN',d))
        if audit is not None:
            log=io.StringIO(); writer=csv.DictWriter(log,fieldnames=['Page','Inverter','Status','Details']); writer.writeheader(); writer.writerows(audit); z.writestr('Verification_Log.csv',log.getvalue())
    return out.getvalue()
