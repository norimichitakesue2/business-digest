import json
g={}
for f in ['_d1210_n1.py','_d1210_n2.py','_d1210_n3.py','_d1210_n4.py','_d1210_m.py','_px1210.py']:
    exec(open(f).read(),g)
news=g['NEWS1']+g['NEWS2']+g['NEWS3']+g['NEWS4']
note=("収集経路：日経朝刊（12月10日付）紙面をChrome MCPで取得（見出し161本、45本のリードを取得）。31件を採用し全件が当日紙面。株価の地合いと10日の相場はWeb（株探・みんかぶ）で補足。"
"前日までと重複する続報（国産ロケット原則、ラピダス、大学入試）は除外。テーマ上限：中東・エネルギー3枠、AI4枠、物価・金利4枠で上限内。"
"業種フロア：通信（空港障害・不正アクセス・英SNS）、小売/消費（減税効果・SRSHD）、食品（第三のノンアル）、人材（連続勤務・同友会×連合）、エンタメ（地方局統合・ANYCOLOR）、建設/不動産（紀尾井町買収）、防衛（レーダー・防衛費・LNG船）、海外非米（仏原発・中国CPI・サムスン・英国）を充足。"
"非・市場目線として食品減税の効果、連続勤務、出産費用ゼロ、ガソリン価格を採用。株価：日経会社情報から国内15銘柄＋1321の終値（12/10まで15営業日）と米国NVDA（12/9）を取得。東急レクリエーション(9631)は日付形式が他と異なりスキップ。時価総額欄は終値で代替。"
"world_fix：本日は木曜で自己点検の対象外。流れの新設・改名・廃止なし。")
px=g['PX']; us={"NVDA":g['US']["NVDA"]}
d={"date_label":"2026年12月10日（木）","date_iso":"2026-12-10","note":note,"flow":g['FLOW'],"masterflow":g['MASTER'],"trends":g['TRENDS'],
"news":news,"companies":g['COMP'],"preds":g['PREDS'],"deeps":g['DEEPS'],"story_map":g['SMAP'],"stories_delta":g['SDELTA'],"sectors_delta":g['SEC'],
"world_arrows":g['ARROWS'],"moves":g['MOVES'],"streams_delta":g['SD'],"world_fix":[],"co_meta":g['COMETA'],
"stocks":{"px":px,"us":us,"views":g['VIEWS'],"market":g['MARKET']}}
json.dump(d,open('day_data.json','w'),ensure_ascii=False,indent=1)
from collections import Counter
print(len(news),Counter(n['ind'] for n in news))
print(sum(1 for n in news if n.get('world')),Counter(n['world']['s'] for n in news))
s=d['stocks'];ks=set(s['px'])|set(s['us']);print('1321' in ks,len(ks),[v['code'] for v in s['views'] if v['code'] not in ks])
