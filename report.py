"""Generate Korean report from measured results. pip install reportlab matplotlib pymupdf"""
from pathlib import Path
import json
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.lib.enums import TA_CENTER

ROOT=Path(__file__).resolve().parent
R=json.loads((ROOT/'results/results.json').read_text(encoding='utf-8'))
M=R['meta']; S=R['summary']
BF=[r for r in S if r['kind']=='bloom']; CM=[r for r in S if r['kind']=='cms']
REPO=sys.argv[1] if len(sys.argv)>1 else ''
OUTPUT=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT.parent/'output/pdf/스트리밍_알고리즘_실험결과보고서.pdf'
OUTPUT.parent.mkdir(parents=True,exist_ok=True)
pdfmetrics.registerFont(TTFont('Malgun','C:/Windows/Fonts/malgun.ttf'))
pdfmetrics.registerFont(TTFont('MalgunB','C:/Windows/Fonts/malgunbd.ttf'))
plt.rcParams.update({'font.family':'Malgun Gothic','font.size':9,'axes.unicode_minus':False})
BLUE='#153D65'; TEAL='#168C8C'
styles={
 'title':ParagraphStyle('title',fontName='MalgunB',fontSize=23,leading=34,textColor=colors.HexColor(BLUE),spaceAfter=18),
 'h':ParagraphStyle('h',fontName='MalgunB',fontSize=15,leading=23,textColor=colors.HexColor(BLUE),spaceAfter=12),
 'sub':ParagraphStyle('sub',fontName='MalgunB',fontSize=11,leading=18,spaceBefore=10,spaceAfter=7),
 'body':ParagraphStyle('body',fontName='Malgun',fontSize=9.4,leading=16,spaceAfter=9,wordWrap='CJK'),
 'small':ParagraphStyle('small',fontName='Malgun',fontSize=7.7,leading=12,spaceAfter=7,wordWrap='CJK'),
 'cell':ParagraphStyle('cell',fontName='Malgun',fontSize=8,leading=12,wordWrap='CJK'),
 'call':ParagraphStyle('call',fontName='MalgunB',fontSize=10,leading=17,textColor=colors.HexColor(BLUE),backColor=colors.HexColor('#E9F3F5'),borderPadding=10,spaceBefore=8,spaceAfter=14,wordWrap='CJK')}
story=[]
def p(text,style='body'): story.append(Paragraph(text,styles[style]))
def gap(n=8): story.append(Spacer(1,n))
def table(headers,rows,widths=None):
    data=[[Paragraph(str(x),styles['cell']) for x in row] for row in [headers]+rows]
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DFEAF1')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),1,colors.HexColor(BLUE)),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#CED9E0')),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
    story.append(t); gap()
def page(title):
    if story: story.append(PageBreak())
    p(title,'h')
def image(name): story.append(Image(str(ROOT/'results'/name),width=475,height=214))
def find(kind,a=0,b=0): return next(r for r in S if (r['kind'],r['a'],r['b'])==(kind,a,b))
def pct(x): return f'{100*x:.3f}%'
def num(x): return f'{x:,.2f}'
def label(r): return f"{r['a']:,}/{r['b']}"

fig,ax=plt.subplots(figsize=(8,3.6)); ax.bar(range(len(BF)),[100*r['fpr'] for r in BF],color=TEAL)
ax.plot(range(len(BF)),[100*r['theory_fpr'] for r in BF],'o--',color=BLUE,label='이론 근사')
ax.set_xticks(range(len(BF)),[label(r) for r in BF],rotation=15); ax.set(xlabel='m (bits) / k',ylabel='False Positive Rate (%)'); ax.legend(); fig.tight_layout(); fig.savefig(ROOT/'results/bloom.png',dpi=180); plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(8,3.6))
axes[0].bar(range(len(CM)),[100*r['mre'] for r in CM],color=TEAL); axes[0].set_ylabel('MRE (%)')
axes[1].bar(range(len(CM)),[r['bytes']/1024 for r in CM],color=BLUE); axes[1].set_ylabel('구조 크기 (KiB)')
for ax in axes: ax.set_xticks(range(len(CM)),[label(r) for r in CM],rotation=45,ha='right'); ax.set_xlabel('width / depth')
fig.tight_layout(); fig.savefig(ROOT/'results/cms.png',dpi=180); plt.close(fig)
selected=[find('set'),find('dict'),find('bloom',32768,6),find('cms',1024,3),find('cms',4096,3)]
names=['Exact set','Exact dict','Bloom 32K/6','CMS 1024/3','CMS 4096/3']
fig,axes=plt.subplots(1,2,figsize=(8,3.6))
axes[0].barh(names,[r['bytes']/1024 for r in selected],color=TEAL); axes[0].set_xlabel('구조 크기 (KiB)')
axes[1].barh(names,[r['seconds'] for r in selected],color=BLUE); axes[1].set_xlabel('전체 처리 시간 (초)')
fig.tight_layout(); fig.savefig(ROOT/'results/performance.png',dpi=180); plt.close(fig)

p('스트리밍 알고리즘 2종 구현 및<br/>정확도·메모리 트레이드오프 분석','title')
p('MovieLens 1M | Bloom Filter · Count-Min Sketch','sub')
p('실험일: 2026년 11월 29일')
if REPO:
    p(f'소스코드 및 실험 결과: <link href="{REPO}" color="#168C8C">{REPO}</link>')
else:
    p('소스코드: GitHub 게시 대기 중인 검토본','call')
p('1. 데이터셋 설명','h')
p(f'GroupLens의 MovieLens 1M 평점 데이터를 사용하였다. 실제 처리한 레코드는 <b>{M["records"]:,}개</b>이며, 스트림에서 관측한 고유 영화는 <b>{M["unique_movies"]:,}개</b>다. 파일 크기는 {M["total_bytes"]:,} bytes이다. 사용자 6,040명이 남긴 1~5점 평점 이벤트를 MovieID 기준으로 분석하였다. [1, 2]')
table(['항목','설정'],[['레코드 형식','UserID::MovieID::Rating::Timestamp'],['스트림 키','MovieID를 ASCII bytes로 표현'],['포함 여부','이 영화가 평점 스트림에 한 번이라도 등장했는가?'],['빈도','이 영화에 대한 평점 이벤트가 몇 건인가?'],['입력 순서','ratings.dat 원본 파일 순서, 시간순 정렬 없음']],[100,375])
p('원본 ZIP에서 ratings.dat만 추출한 뒤 바이너리 파일을 한 줄씩 순회한다. 이벤트 목록과 정렬된 전체 데이터는 만들지 않는다. 정답 자료구조는 검증용으로 별도 계산하며 근사 알고리즘의 상태에 포함하지 않는다.')
p('연구 범위','sub')
p('두 알고리즘은 목적이 다르므로 FPR과 빈도 상대오차의 수치를 직접 순위화하지 않는다. 동일한 이벤트 스트림에서 각 목적에 필요한 메모리와 처리 비용을 비교한다. 영화 종류보다 이벤트 수가 훨씬 많은 반복 키 환경이다.')

page('2. 알고리즘 개요와 구현 방식')
p('Bloom Filter','sub')
p('m개 비트와 k개 해시 위치로 집합을 표현한다. 삽입 시 모든 위치를 1로 설정하고, 질의 시 한 비트라도 0이면 미포함, 모두 1이면 포함 가능으로 판정한다. 삭제가 없는 삽입 전용 구조에서 False Negative는 없지만 충돌로 False Positive가 발생한다. 비트 저장과 판정 로직을 직접 구현하였다. [3]')
p('이론 근사: p ≈ (1 - exp(-kn/m))^k, 최적 k ≈ (m/n) ln 2.<br/>공간 O(m) bits, 삽입·질의 O(k). 여기서 n은 전체 이벤트 수가 아닌 고유 키 수이다.','call')
p('bytearray에 비트를 압축 저장한다. BLAKE2b 128-bit 출력에서 h1, h2를 구하고 g_i(x)=(h1+i·h2) mod m을 사용한다. m은 2의 거듭제곱이며 h2는 홀수로 만들어 순환 주기를 확보한다. 반복 삽입도 매번 수행하며 키별 해시 캐시는 사용하지 않는다.')
p('Count-Min Sketch','sub')
p('depth=d행, width=w열의 카운터 배열을 유지한다. 이벤트마다 각 행의 해당 위치에 1을 더하고, 질의 시 d개 카운터의 최솟값을 빈도 추정값으로 반환한다. 양의 업데이트만 사용하는 본 실험에서는 충돌 때문에 과대 추정하며 과소 추정하지 않는다. [4]')
p('이론적 설계식: w ≈ e/ε, d ≈ ln(1/δ). 독립 해시 가정에서 개별 키에 대해 오차 ≤ εN일 확률은 적어도 1-δ이다.<br/>공간 8wd bytes, 삽입·질의 O(d).','call')
p('array("Q")로 64-bit unsigned 카운터를 저장한다. BLAKE2b 512-bit 출력을 64-bit 조각으로 나누어 행별 해시에 사용하므로 d를 늘려도 앞쪽 행은 동일하다. 시드별 person 값으로 해시를 고정한다. 최대 카운터는 N 이하이므로 이번 입력에서는 overflow가 없다.')
p('BLAKE2b는 표준 라이브러리를 사용한다. Bloom/CMS 핵심 갱신·조회·저장 구조는 직접 구현하였다. 해시 조각은 실용적 선택이며, 독립 universal hash family에 대한 형식적 보장은 검증하지 않았다. 이론식은 참고 기준으로 사용한다.')

page('3. 실험 환경·파라미터·측정 절차')
table(['항목','측정 환경'],[['운영체제',M['platform']],['Python',M['python'].split('\n')[0]],['CPU',M['cpu']],['논리 CPU 수',M['logical_cpus']],['실행 방식','단일 Python 프로세스·단일 스레드, CPU 연산'],['반복','시드 17, 29, 43 / 설정별 3회 / 총 45회']],[95,380])
table(['구조','비교 파라미터'],[['Bloom Filter','(m,k) = (16384,3), (32768,1/3/6/12), (65536,6), (131072,6)'],['Count-Min Sketch','(w,d) = (256,3), (1024,1/3/5/8), (4096,3)'],['정확한 기준선','set 포함 여부 / dictionary 영화별 빈도']],[100,375])
p('측정 절차','sub')
p('① 별도 순회로 정확한 dictionary 빈도와 set을 계산한다. ② 시드 20261129로 전체 실행 순서를 섞는다. ③ 매 실행에서 빈 구조를 생성하고 파일을 처음부터 한 줄씩 읽으며 갱신한다. ④ 종료 후 정답과 비교하고 구조 크기를 계산한다. ⑤ 결과 JSON·CSV에 개별 실행값과 요약값을 저장한다.')
p('시간은 perf_counter로 구조 생성·파일 열기·읽기·파싱·갱신을 포함해 측정한다. 다운로드·압축 해제·정답 생성·평가 질의·메모리 계산은 제외한다. 보고한 시간은 3회 중앙값이며 처리량=N/중앙값이다. OS 파일 캐시를 강제로 비우지 않았으므로 결과는 캐시가 있는 반복 실행 환경에 해당한다.')
p('메모리는 sys.getsizeof 기반으로 인스턴스·__dict__·배열·필드 및 정확한 자료구조의 키/값을 재귀 합산하고 동일 객체 ID를 한 번만 센다. 이는 자료구조 크기이며 프로세스 RSS 또는 최대 메모리가 아니다. 평가용 정답·음성 질의 목록은 제외한다. 배열 payload와 객체 부가 비용을 구분한다.')
p('시드별 오차는 평균 및 최솟값~최댓값으로 보고한다. 해시 시드와 실행 잡음이 함께 달라지므로 시간 차이를 해시 시드의 인과 효과로 해석하지 않는다. 정답 set/dictionary도 동일 파서와 순회 방식을 사용한다.','small')

page('4. 정확도 비교 결과: Bloom Filter')
p('관측된 모든 영화에 대한 포함 판정으로 FN을 검사하였다. 음성 질의는 원본 MovieID와 겹치지 않는 10,000,000~10,099,999의 ASCII 표현 100,000개이다. FPR=FP/100,000이며 시드 3개의 평균을 사용한다. 이 질의군의 결과가 모든 서비스 키 분포를 대표하는 것은 아니다.')
table(['m bits','k','payload KiB','FPR 평균','FPR 범위','이론 FPR'],[[f"{r['a']:,}",r['b'],f"{r['payload_bytes']/1024:.1f}",pct(r['fpr']),f"{100*r['fpr_min']:.3f}~{100*r['fpr_max']:.3f}%",pct(r['theory_fpr'])] for r in BF],[70,30,80,85,115,95])
image('bloom.png')
b1=find('bloom',32768,1); b6=find('bloom',32768,6); b12=find('bloom',32768,12)
p(f'<b>모든 설정·시드에서 FN=0.</b> 동일한 32,768 bits에서 k를 1→6으로 늘리면 평균 FPR은 {pct(b1["fpr"])}→{pct(b6["fpr"])}로 낮아졌다. 그러나 k=12에서는 {pct(b12["fpr"])}로 다시 증가했다. 실제 n={M["unique_movies"]:,}에서 최적 k 근사는 {32768/M["unique_movies"]*0.693147:.2f}이므로 k=6 부근이 유리하다.','call')
p('고정 k=6에서 배열 크기를 늘리면 충돌과 FPR이 감소한다. k가 지나치게 크면 비트 포화와 연산량이 함께 증가하므로 “해시를 많이 쓰면 항상 좋아진다”는 결론은 성립하지 않는다. 이론값과 실측값의 차이는 유한 크기·시드·음성 질의군·double hashing의 영향을 받는다.')

page('5. 정확도 비교 결과: Count-Min Sketch')
p('관측된 모든 영화의 정확한 빈도 f와 추정 빈도 f̂를 비교하였다. MAE=평균(f̂-f), MRE=평균((f̂-f)/f), P95는 영화별 상대오차의 nearest-rank 95백분위수이다. 희귀 영화의 작은 분모 때문에 MRE가 커질 수 있어 weighted relative error도 함께 측정하였다.')
table(['w / d','MAE (건)','MRE 평균','P95 상대오차','정확 일치율','가중 상대오차'],[[label(r),num(r['mae']),pct(r['mre']),pct(r['p95re']),pct(r['exact_fraction']),pct(r['wmre'])] for r in CM],[75,65,80,90,80,85])
image('cms.png')
csmall=find('cms',256,3); cmain=find('cms',1024,3); cbig=find('cms',4096,3)
p(f'<b>모든 설정·시드·관측 영화에서 f̂ ≥ f.</b> d=3에서 w를 256→4,096으로 늘리면 MRE는 {pct(csmall["mre"])}→{pct(cbig["mre"])}로 감소했다. 카운터 payload는 6→96 KiB로 16배 증가했다.','call')
p(f'w=1,024, d=3에서 ε≈{cmain["epsilon"]:.6f}, δ≈{cmain["delta"]:.4f}, εN≈{cmain["epsilon"]*M["records"]:,.1f}건이다. 이는 상대오차가 아니라 이벤트 총량에 대한 가산 오차의 설계 기준이다. 이 실험의 해시 구현에 대해 해당 확률 보장을 증명한 것은 아니다.')
p('동일 w·시드에서 d를 늘릴 때 기존 행을 유지하므로 각 키의 최솟값은 증가하지 않는다. 정확도 개선은 포화될 수 있지만 메모리와 업데이트 횟수는 계속 늘어난다. CMS 단독으로는 키 목록을 복원할 수 없으며, 이번 평가는 정답에 있는 영화 ID를 질의하였다.')
p(f'시드별 MRE 범위: (1,024/3) {pct(cmain["mre_min"])}~{pct(cmain["mre_max"])}, (4,096/3) {pct(cbig["mre_min"])}~{pct(cbig["mre_max"])}. 전체 시드별 측정값은 저장소의 runs.csv에 제공한다.','small')
p('빈도별 차이: w=4,096, d=3, 시드 17에서 최다 빈도 영화 2858은 3,428건을 정확히 추정했다. 영화 1270은 2,583→2,713건으로 약 5.03% 과대 추정했다. 전체 MRE는 희귀 영화의 큰 상대오차에 민감하므로 희귀 키의 정확한 과금·집계에는 이 설정이 부적합하다.','small')

page('6. 메모리·처리 시간 비교 결과')
table(['구조 / 파라미터','구조 KiB','시간 중앙값 (초)','시간 범위 (초)','처리량 (건/초)'],[[names[i],f"{r['bytes']/1024:.2f}",f"{r['seconds']:.3f}",f"{r['seconds_min']:.3f}~{r['seconds_max']:.3f}",f"{r['throughput']:,.0f}"] for i,r in enumerate(selected)],[110,65,105,105,90])
image('performance.png')
bs=find('set'); ds=find('dict')
p(f'Bloom (32,768/6)은 정확한 set 대비 구조 크기를 약 <b>{bs["bytes"]/b6["bytes"]:.1f}배</b> 줄였다. CMS (1,024/3)은 정확한 dictionary 대비 약 <b>{ds["bytes"]/cmain["bytes"]:.1f}배</b>, CMS (4,096/3)은 약 <b>{ds["bytes"]/cbig["bytes"]:.1f}배</b> 작았다. 1 KiB=1,024 bytes이다.')
p('전체 파라미터의 시간·크기','sub')
table(['Bloom m/k','구조 KiB','시간 (초)','CMS w/d','구조 KiB','시간 (초)'],[[label(BF[i]),f"{BF[i]['bytes']/1024:.2f}",f"{BF[i]['seconds']:.3f}",label(CM[i]) if i<len(CM) else '',f"{CM[i]['bytes']/1024:.2f}" if i<len(CM) else '',f"{CM[i]['seconds']:.3f}" if i<len(CM) else ''] for i in range(len(BF))],[85,70,70,100,75,75])
p('정확한 set/dictionary가 더 빨랐다. 작은 정수 문자열 도메인과 Python 내장 C 구현에 비해, 근사 구조는 Python 루프·암호학적 해시·여러 위치 갱신의 비용을 부담한다. 따라서 메모리 이점이 곧 처리 속도 이점을 뜻하지 않는다.','small')

page('7. 알고리즘별 장단점과 최종 분석')
table(['알고리즘','장점','단점 / 적용 조건'],[['Bloom Filter','매우 작은 비트 배열, FN 없음, 미포함을 빠르게 확정','FP 가능, 빈도·원소 목록 복원 불가, 기본형 삭제 불가'],['Count-Min Sketch','키 종류에 무관한 고정 배열, 빈도 추정, 동일 해시·차원일 때 병합 가능','과대 추정, 희귀 키 상대오차 큼, 키 목록·상위 항목을 단독 복원하지 못함'],['정확한 set/dictionary','정확한 판정·빈도, 본 실험에서 가장 빠름','고유 키 수에 비례하는 상태 증가']],[95,180,200])
p('질문 1. 정확도와 메모리 사이에는 어떤 trade-off가 있었는가?','sub')
p(f'Bloom은 같은 k=6에서 비트 수를 32,768→131,072로 늘려 FPR을 {pct(b6["fpr"])}→{pct(find("bloom",131072,6)["fpr"])}로 줄였다. CMS는 d=3, w=256→4,096에서 payload가 16배 늘고 MRE가 크게 감소했다. <b>작은 상태는 더 많은 충돌과 오차를 대가로 얻었다.</b>','call')
p('질문 2. 파라미터 증가가 항상 성능 향상으로 이어졌는가?','sub')
p(f'<b>아니다.</b> Bloom의 k=6→12는 같은 배열에서 FPR을 높이고 처리 시간을 {b6["seconds"]:.3f}→{b12["seconds"]:.3f}초로 늘렸다. CMS의 d 증가는 같은 해시 행을 유지하면 빈도 오차를 악화시키지 않지만, 메모리·시간 비용은 늘어난다. width 증가도 오류 개선과 더 큰 메모리 비용을 함께 가진다.')
p('질문 3. 어떤 알고리즘이 가장 실용적인가?','sub')
p('<b>빈도 중심의 로그 분석 목적에서는 CMS가 더 실용적이다.</b> 요청·상품·페이지별 빈도를 작은 고정 상태로 추정할 수 있기 때문이다. 포함 여부를 통한 외부 저장소 조회 절감이 목적이라면 Bloom이 적합하다. 단, 이번처럼 고유 키가 수천 개인 경우에는 정확한 dictionary가 속도와 정확도 모두 유리해 우선 선택할 수 있다.')
p('질문 4. 실제 서비스 로그 분석에는 무엇을 선택할 것인가?','sub')
p('<b>고유 키가 매우 많은 이벤트 빈도 집계에는 CMS를 선택한다.</b> 시간 창별 스케치를 교체해 누적량을 제한하고, 이미 알고 있는 키 후보를 질의한다. 상위 항목 탐색에는 별도 후보 구조가 필요하다. 중복 여부·캐시 조회 전 필터링에는 Bloom을 함께 쓸 수 있으나, Bloom의 “포함 가능”만으로 이벤트를 폐기하면 FP만큼 정상 이벤트를 잃을 수 있어 정확한 저장소로 재확인한다.')

page('8. 결론·재현 방법·참고문헌')
p('결론','sub')
p(f'{M["records"]:,}개 실제 평점 이벤트를 스트리밍 처리하여 두 알고리즘을 구현하고 정확한 기준선과 비교하였다. Bloom은 극소 메모리로 포함 여부를 판정하고, CMS는 제한된 메모리로 빈도를 추정했다. 메모리를 늘리면 충돌은 줄었지만 모든 파라미터 증가가 유리하지 않았으며, 이번 Python 구현은 정확한 내장 자료구조보다 느렸다. 선택 기준은 단일 오차 수치가 아니라 <b>업무 목적·고유 키 수·허용 오차·메모리 예산</b>이다.')
p('해석 범위','sub')
p('고유 영화 수가 적은 한 데이터셋, 단일 장비·프로세스, 고정 음성 질의군, 해시 시드 3개에 대한 결과이다. 시드 범위는 신뢰구간이 아니다. 시간순 변동·분산 처리·다중 동시 요청·대규모 키 도메인에 대한 성능은 추가 실험이 필요하다. 검증 과정은 정확한 정답을 보관하므로 실험 프로세스 전체가 근사 구조 크기만 사용하는 것은 아니다.')
p('재현 방법','sub')
p('Python 3.11 이상에서 python experiment.py --check로 기본 불변식을 검사한 뒤 python experiment.py를 실행한다. 원본 ZIP 다운로드·추출 후 모든 설정을 실행하고 results/results.json과 runs.csv를 생성한다. PDF는 reportlab·matplotlib·pymupdf 설치 후 python report.py &lt;GitHub URL&gt;로 재생성한다.')
if REPO: p(f'<link href="{REPO}" color="#168C8C">{REPO}</link>')
p('입력 파일 검증 SHA-256','sub')
p(f'ZIP: {M["archive_sha256"]}<br/>ratings.dat: {M["ratings_sha256"]}','small')
p('참고문헌','sub')
p('[1] Harper, F. M. &amp; Konstan, J. A. (2015). The MovieLens Datasets: History and Context. ACM TiiS 5(4), Article 19. DOI: <link href="https://doi.org/10.1145/2827872">10.1145/2827872</link>.','small')
p('[2] GroupLens. MovieLens 1M 데이터 및 README. <link href="https://grouplens.org/datasets/movielens/1m/">grouplens.org/datasets/movielens/1m/</link><br/><link href="https://files.grouplens.org/datasets/movielens/ml-1m-README.txt">files.grouplens.org/datasets/movielens/ml-1m-README.txt</link>','small')
p('[3] Kirsch, A. &amp; Mitzenmacher, M. (2008). Less Hashing, Same Performance: Building a Better Bloom Filter. Random Structures &amp; Algorithms 33, 187-218. DOI: <link href="https://doi.org/10.1002/rsa.20208">10.1002/rsa.20208</link>.','small')
p('[4] Cormode, G. &amp; Muthukrishnan, S. (2005). An Improved Data Stream Summary: The Count-Min Sketch and Its Applications. Journal of Algorithms 55, 58-75. DOI: <link href="https://doi.org/10.1016/j.jalgor.2003.12.001">10.1016/j.jalgor.2003.12.001</link>.','small')

def footer(c,doc):
    c.setStrokeColor(colors.HexColor('#CBD9E2')); c.line(58,45,537,45)
    c.setFont('Malgun',7); c.setFillColor(colors.HexColor(BLUE)); c.drawString(58,31,'STREAMING ALGORITHMS | MovieLens 1M'); c.drawRightString(537,31,f'{doc.page}')

doc=SimpleDocTemplate(str(OUTPUT),pagesize=(595.28,841.89),rightMargin=58,leftMargin=58,topMargin=48,bottomMargin=58,title='스트리밍 알고리즘 2종 구현 및 정확도·메모리 트레이드오프 분석',author='')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUTPUT)
