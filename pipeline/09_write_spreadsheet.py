"""Step 9: write outputs/lowermost-barrier-differences.xlsx."""
import project  # sets the working directory to the project root
import pickle,pandas as pd,numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as CL
x,M,S,nxt,upl,inv,untr,adm=pickle.load(open('data/work/sd.pkl','rb'))
wb=Workbook();F='Arial';HF=PatternFill('solid',fgColor='13242E')
def sheet(t,note,cols,rows,fmt,wrap=()):
    w=wb.create_sheet(t);w['A1']=note;w['A1'].font=Font(name=F,size=10,italic=True);w['A1'].alignment=Alignment(wrap_text=True,vertical='top');w.merge_cells(start_row=1,start_column=1,end_row=1,end_column=min(len(cols),9));w.row_dimensions[1].height=62
    for c,(h,wd) in enumerate(cols,1):
        k=w.cell(3,c,h);k.font=Font(name=F,size=10,bold=True,color='FFFFFF');k.fill=HF;k.alignment=Alignment(wrap_text=True,vertical='center');w.column_dimensions[CL(c)].width=wd
    w.row_dimensions[3].height=58
    f0=Font(name=F,size=10)
    for r,row in enumerate(rows,4):
        for c,v in enumerate(row,1):
            if isinstance(v,(float,np.floating)):v=None if v!=v else round(float(v),5 if cols[c-1][0] in('Latitude','Longitude') else 2)
            elif isinstance(v,np.integer):v=int(v)
            elif isinstance(v,str) and v.startswith('=') is False and v=='':v=None
            k=w.cell(r,c,v);k.font=f0
            if c in fmt:k.number_format=fmt[c]
            if c in wrap:k.alignment=Alignment(wrap_text=True,vertical='top')
    w.freeze_panes=w.cell(4,4);w.auto_filter.ref=f'A3:{CL(len(cols))}{3+len(rows)}'
    w.page_setup.orientation='landscape';w.page_setup.fitToWidth=1;w.page_setup.fitToHeight=0;w.sheet_properties.pageSetUpPr.fitToPage=True;w.print_title_rows='3:3'
    return w
order=sorted(M,key=lambda i:(str(M[i]['s']),M[i]['r'],M[i]['n']))
main={};near={}
for i,(f,nf,nr) in nxt.items():
    if f:main[i]=max(f,key=lambda r:r[2]);near[i]=min(f,key=lambda r:r[1])
def how(i):
    if i in untr:return 'Not traced'
    f,nf,_=nxt[i]
    if i in adm and adm[i]=='hand':return 'Added by hand (in neither dam layer)'
    if i in adm:return 'All Dams layer dam that matches the spreadsheet length'+(' (Upstream Barriers on other branches)' if len(f)>1 else '')
    if nf==0:return 'No dam found upstream'
    if i not in main:return 'Stop point not identified in either inventory'
    return 'Upstream Barriers layer or another lowermost barrier'
def main_note(i):
    if i in untr:return 'Not traced'
    if nxt[i][1]==0:return 'None found'
    return S[main[i][0]]['n'] if i in main else 'Not identified'
LAM='Not necessarily. Not assessed here'
def lam(i):
    if i not in main:return None
    return 'On the lowermost barriers list' if 'low' in S[main[i][0]] else LAM
# all barriers
rows=[]
for i in order:
    b=M[i];m=main.get(i);n=near.get(i)
    rows.append([i+2,b['n'],b['r'],b['s'],b['nx'],b['tn'],b['t'],b['tt'],main_note(i),S[m[0]]['r'] if m else None,m[1] if m else None,m[2] if m else None,m[3] if m else None,lam(i),S[n[0]]['n'] if n and n[0]!=m[0] else ('Same dam' if n else None),n[1] if n else None,nxt[i][1] if i in nxt else None,nxt[i][2] if i in nxt else None,how(i),x.Y[i],x.X[i]])
N1='0.0;-0.0;0.0'.replace('0.0','#,##0.0')
cA=[('Spreadsheet row',11),('Lowermost barrier',32),('River',24),('State / province',10),('Spreadsheet: km to next barrier',13),('Map: km to next barrier(s)',12),('Spreadsheet: km whole network',13),('Map: km whole network',12),('Next barrier upstream (the one with the most stream above it)',36),('River of next barrier',24),('Distance upriver to it (km)',12),('Total stream above it (km)',12),('Stream above it, up to the following dams (km)',14),('Does the next barrier block sea lamprey?',30),('Nearest next barrier, if different',32),('Distance upriver to nearest (km)',12),('Number of next barriers (all branches)',11),('All dams found upstream',11),('How the next barrier was set',34),('Latitude',10),('Longitude',10)]
fA={5:N1,6:N1,7:N1,8:N1,11:N1,12:N1,13:N1,16:N1,20:'0.0000',21:'0.0000'}
wA=sheet('Next barrier upstream','One row per lowermost barrier. A river system can have several "next" dams, one on each branch; this shows the one with the most stream above it, plus the nearest one. The next barrier upstream does NOT necessarily block sea lamprey: these dams come from general inventories and have not been assessed for lamprey passage.',cA,rows,fA)
rA={r[0]:k for k,r in enumerate(rows,4)}
# differences
big=lambda a,b:a is not None and b is not None and abs(a-b)>max(2,.2*b)
dr=[]
for i in order:
    b=M[i]
    if i in untr:continue
    A1=big(b['tn'],b['nx']);A2=big(inv[i],b['nx']);A3=big(b['tt'],b['t'])
    if not(A1 or A2 or A3):continue
    w=[]
    if A1:w.append('Next-barrier length: map differs from spreadsheet')
    if A2 and not A1:w.append('Next-barrier length: Upstream Barriers layer alone differs; map uses a matching All Dams dam')
    if A3:w.append('Whole-network length differs')
    dr.append((i,w))
dr.sort(key=lambda t:-max(abs((M[t[0]]['tn'] or 0)-(M[t[0]]['nx'] or 0)),abs(inv[t[0]]-(M[t[0]]['nx'] or 0))))
rows2=[]
for k,(i,w) in enumerate(dr,4):
    b=M[i];rows2.append([i+2,b['n'],b['r'],b['s'],b['nx'],b['tn'],f'=F{k}-E{k}',f'=IF(E{k}=0,"",G{k}/E{k})',inv[i],f'=I{k}-E{k}',b['t'],b['tt'],f'=L{k}-K{k}',f'=IF(K{k}=0,"",M{k}/K{k})','; '.join(w),main_note(i),how(i)])
cD=[('Spreadsheet row',11),('Lowermost barrier',32),('River',24),('State / province',10),('Spreadsheet: km to next barrier',13),('Map: km to next barrier(s)',12),('Difference (km)',12),('Difference (%)',11),('Km to next barrier using only the Upstream Barriers layer',14),('Upstream Barriers layer only, minus spreadsheet (km)',14),('Spreadsheet: km whole network',13),('Map: km whole network',12),('Difference (km)',12),('Difference (%)',11),('What differs',44),('Next barrier upstream (may not block sea lamprey)',36),('How the next barrier was set',34)]
wD=sheet('Differences','Barriers where a length differs from the GLFC spreadsheet by more than 20% and more than 2 km. Largest first. Column I shows what the Upstream Barriers layer gives on its own, before any matching All Dams dam was used. The next barrier upstream does NOT necessarily block sea lamprey.',cD,rows2,{5:N1,6:N1,7:N1,8:'0%',9:N1,10:N1,11:N1,12:N1,13:N1,14:'0%'},wrap=(15,))
# upstream
rk={i:k for k,i in enumerate(order)};ur=[]
for (i,k,dd,a,b,fr) in sorted(upl,key=lambda t:(rk[t[0]],t[2])):
    s=S[k];m=M[i];ur.append([i+2,m['n'],m['r'],m['s'],s['n'],s['r'],s['st'],'Yes' if fr else 'No',dd,a,b,'On the lowermost barriers list' if 'low' in s else LAM,s['yr'] if s['yr'] and s['yr']>1500 else None,s['pu'],s['src'],s['did'],s['note'],s['lat'],s['lon']])
cU=[('Spreadsheet row',11),('Lowermost barrier (downstream)',32),('River',24),('State / province',10),('Upstream dam',36),('River of upstream dam',26),('State / province of dam',14),('Next barrier above the lowermost barrier?',13),('Distance upriver from lowermost barrier (km)',14),('Total stream above this dam (km)',13),('Stream above it, up to the following dams (km)',14),('Does it block sea lamprey?',30),('Year built',9),('Purpose',20),('Source',32),('Dam ID',11),('Source notes',44),('Latitude',10),('Longitude',10)]
wU=sheet('All upstream dams','Every dam found above each lowermost barrier, nearest first. Filter column B to see one barrier. Upstream totals overlap (a dam lower down includes everything above it), so do not add up column J. A dam above two listed barriers appears under both. These dams do NOT necessarily block sea lamprey; some may be breached or removed.',cU,ur,{9:N1,10:N1,11:N1,13:'0',18:'0.0000',19:'0.0000'})
# read me
w=wb['Sheet'];w.title='Read me';w.column_dimensions['A'].width=46;w.column_dimensions['B'].width=95
def put(r,a,b=None,h=False):
    w.cell(r,1,a).font=Font(name=F,size=14 if r==1 else 10,bold=h or r==1);w.cell(r,1).alignment=Alignment(wrap_text=True,vertical='top')
    if b is not None:
        c=w.cell(r,2,b);c.font=Font(name=F,size=10);c.alignment=Alignment(wrap_text=True,vertical='top',horizontal='left');c.number_format='#,##0'
        if isinstance(b,str) and b[0]!='=':w.row_dimensions[r].height=14*max(1,-(-len(b)//98))+2
L=[('Lowermost barriers: differences and upstream dams',),(),
('Important','The next barrier upstream does not necessarily block sea lamprey. Apart from structures on the lowermost barriers list, the upstream dams come from general dam inventories and were not assessed for lamprey passage. Some may be passable, breached or removed.'),(),
('At a glance',),
('Lowermost barriers in this workbook',f"=COUNTA('Next barrier upstream'!B4:B{3+len(rows)})"),
('Barriers in the Differences tab',f"=COUNTA(Differences!B4:B{3+len(rows2)})"),
('Spreadsheet: total km to next barrier',f"=SUM('Next barrier upstream'!E4:E{3+len(rows)})"),
('Map: total km to next barrier(s)',f"=SUM('Next barrier upstream'!F4:F{3+len(rows)})"),
('Rows in All upstream dams',f"=COUNTA('All upstream dams'!E4:E{3+len(ur)})"),(),
('Where the data came from',),
('Lowermost barriers list','GLFC lowermost-barriers.xlsx, sheet "Barriers 8_4_2022". "Spreadsheet row" is the row number in that sheet.'),
('Streams','High Resolution NHDPlus Flowlines for the Great Lakes Basin (GLAHF), simplified for display. Lengths are the LengthKM values and include small and seasonal channels.'),
('Sea Lamprey Upstream Barriers','ArcGIS layer by alinas_msugis (Michigan State University), item 44ba6c284aa74c3f8638fdae2a768f69, 4,881 points. Used first.'),
('Great Lakes All Dams Public','ArcGIS layer by the same owner, item f8898283a368459ab477109233e3ea0e, 8,356 points. Its item page lists no source, description or licence. Used as a next barrier only where it matches the spreadsheet length (point within 400 m of the stream). Other dams within 30 m of a stream are listed in All upstream dams but do not stop the traces.'),
('Rule used on the map','Traces stop at the Upstream Barriers layer and at other lowermost barriers. An All Dams dam is used as the next barrier only where the spreadsheet length closely matches it. Map pop-ups show spreadsheet values only. No positions are inferred.'),
('Added by hand','Cooke, Hardy, Hodenpyl, Four Mile and Buchanan dams are in neither layer. They were added at published coordinates: Cooke and Hardy from Wikipedia, the other three from gridinfo.com plant pages.'),(),
('How to read the lengths',),
('Km to next barrier(s)','All streams above the barrier, tributaries included, until the first barrier on every branch. It is not the distance along the river.'),
('Distance upriver','Distance along the mapped channel from the lowermost barrier to the dam.'),
('Total stream above a dam','Every mapped stream above that dam, including above other dams further up. These overlap, so do not add them.'),
('Not traced','; '.join(M[i]['n'] for i in untr)+'. No upstream network could be traced for these.'),
('Known limits','Oswego River Lock 3 plots at Minetto Dam (Lock 5) and its alias in the spreadsheet says so. New York lengths in the spreadsheet often look like rounded estimates. Waterfalls are not included.')]
for r,t in enumerate(L,1):
    if t:put(r,t[0],t[1] if len(t)>1 else None,h=len(t)==1 or t[0]=='Important')
w['B3'].font=Font(name=F,size=10,bold=True);w['A3'].fill=w['B3'].fill=PatternFill('solid',fgColor='FCE4DC')
wb._sheets=[wb[n] for n in('Read me','Differences','Next barrier upstream','All upstream dams')]
wb.save('outputs/lowermost-barrier-differences.xlsx')
print(len(rows),'barriers;',len(rows2),'differences;',len(ur),'upstream dam rows')
