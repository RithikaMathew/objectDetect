"""Readable evidence workbook, explicitly requested openpyxl authoring."""
import json
import math
from pathlib import Path
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter


def build(folder):
    folder=Path(folder);data=json.loads((folder/'data.json').read_text());wb=Workbook();wb.remove(wb.active)
    incomplete=any(s['status']!='ok' for s in data['statuses'])
    overview=[dict(item='Status',value='INCOMPLETE — read Run_Status and Flags' if incomplete else 'Phase A automatic checks complete; no accuracy validation'),
        dict(item='Run ID',value=data['run_id']),dict(item='Scope',value='18 existing selected 2019 clips; no new detector inference'),
        dict(item='Reference',value='Separate workbook rider sample; no matched-rider or window truth'),
        dict(item='Units',value='Historic mph remains conditional on learned mapping. Pixel/time diagnostics do not establish physical speed.'),
        dict(item='Missing ARA',value='No shared road axis/contact provenance: unavailable rather than guessed.'),
        dict(item='Uncertainty',value='Our-side videos/riders bootstrap; reference-side rider-row bootstrap assumes independent rows. Session clusters unknown.'),
        dict(item='Comparison',value='Site-level descriptive agreement; facility/direction correspondence unverified. No scale correction.'),
        dict(item='Time base',value='Fresh decoded-frame audits distinguished from historic packet PTS. Image similarity is not proof of duplicate frames.'),
        dict(item='Evaluation',value='Detection_Eval remains not run until independent complete labels exist.'),
        dict(item='Reproduction',value='bash vision3/best/test_colonial/submit_phaseA.sh; each execution creates a new run folder'),
        dict(item='Source hashes',value='See Sources sheet for one immutable input fingerprint per row')]
    overview.extend(data.get('overview_extra',[]))
    run_status=[{k:v for k,v in s.items() if k not in ('source_hashes',)} for s in data['statuses']]
    for table in ('TimeBase','Original_TimeBase'):
        run_status.extend(dict(stage='A3',unit=table,clip_key=r.get('clip_key'),status=r.get('status','not_run'),reason=r.get('reason','Decoded PTS and sampled image diagnostic completed; burned-in clock not reviewed'),path=r.get('path')) for r in data['tables'].get(table,[]))
    tables={'README':overview,'Run_Status':run_status,'Sources':[dict(path=k,sha256=v) for k,v in data['source_hashes'].items()],**data['tables']}
    for name,rows in tables.items():
        ws=wb.create_sheet(name);ws.sheet_view.showGridLines=False
        rows=rows or [dict(status='not_run',reason='No rows available')]
        columns=list(dict.fromkeys(k for r in rows for k in r))
        ws.append(columns)
        for row in rows:
            values=[]
            for key in columns:
                value=row.get(key)
                if isinstance(value,(dict,list)):value=json.dumps(value,sort_keys=True)
                values.append(value)
            ws.append(values)
            for cell in ws[ws.max_row]:
                if isinstance(cell.value,str):cell.data_type='s'  # provenance text never becomes a formula
        ws.freeze_panes='B2';ws.auto_filter.ref=ws.dimensions
        ws.row_dimensions[1].height=48
        for cell in ws[1]:cell.fill=PatternFill('solid',fgColor='173E4B');cell.font=Font(name='Calibri',bold=True,color='FFFFFF',size=11);cell.alignment=Alignment(wrap_text=True,vertical='center')
        for i,key in enumerate(columns,1):
            text=key.lower();width=24
            if any(word in text for word in ('reason','note','source','assumption','provenance','value','path')):width=48
            if name=='README':width=26 if i==1 else 105
            ws.column_dimensions[get_column_letter(i)].width=width
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font=Font(name='Calibri',size=10,color='19343D')
                cell.alignment=Alignment(vertical='top',wrap_text=True)
                if isinstance(cell.value,float):cell.number_format='0.000'
                if cell.row%2==0:cell.fill=PatternFill('solid',fgColor='F0F6F7')
            max_lines=max(max(1,math.ceil(len(str(cell.value or ''))/max(10,ws.column_dimensions[cell.column_letter].width-2))) for cell in row)
            ws.row_dimensions[row[0].row].height=min(150,max(30,14*max_lines+8))
        ws.sheet_properties.pageSetUpPr.fitToPage=True
        ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A3;ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0
        ws.print_title_rows='1:1'
    name='results_'+data.get('report_phase','phaseA')+'_'+data['run_id']+('_INCOMPLETE' if incomplete else '')+'.xlsx'
    path=folder/name;wb.save(path)
    verify=load_workbook(path,data_only=False)
    assert len(verify['Manifest']['A'])-1==len(data['tables']['Manifest'])
    assert all(cell.data_type!='e' for ws in verify for row in ws for cell in row)
    write=dict(sheets=verify.sheetnames,manifest_rows=verify['Manifest'].max_row-1,formula_errors=0,incomplete=incomplete)
    (folder/'workbook_verification.json').write_text(json.dumps(write,indent=2)+'\n')
    return path
