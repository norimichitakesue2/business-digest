import json
exec(open('_d1221_n1.py').read()); exec(open('_d1221_n2.py').read()); exec(open('_d1221_n3.py').read())
note=("収集経路: 日経朝刊（12/21付）紙面をChrome MCPで取得（成功）。月曜朝刊は世論調査・政治・スポーツ面が中心でビジネス面が薄いため、日経電子版の速報・business/markets/technology/international各カテゴリ（21日公開分）で補完。当日（21日）・前日公開記事のみ採用、前日までのダイジェストとの重複（新築マンション23区、ハイアット京阪、3メガの預金金利、三菱ケミカル分社など）は除外。"
 "テーマ上限: 最大はサイバー・金利で各4枠（上限内）。業種フロア: 通信・小売・食品・人材・エンタメ・建設・防衛/宇宙・海外(非米)を各1件以上確保。食品は当日ソースが薄くJTの買収提案（たばこ）で充当、砂糖値上げは前週のDM三井製糖と重複するため見送り。"
 "株価: 日経会社情報から16銘柄＋1321の終値（12/1〜12/21）と指標を取得。NVDAは米国の最新取引日12/18の値。長期金利は2.705%（債券15時の記事・マーケット面）。象印・ペプチドリームの発表は取引時間後とみられ当日の株価には未反映。"
 "世界の流れ: 月曜の自己点検で直近7日の振り分けを確認し6件を修正（薬価引き下げ bloc→null、子どものSNS規制 cyber→null、家事時短マンション rate→null など、主因が流れの仕組みに当たらないもの）。流れの新設・改名・廃止はなし。")
d={"date_label":"2026年12月21日（月）","date_iso":"2026-12-21","note":note,"flow":flow,"masterflow":masterflow,"trends":trends,"news":news,"companies":companies,"preds":preds,"deeps":deeps,"story_map":story_map,"stories_delta":stories_delta,"sectors_delta":sectors_delta,"world_arrows":world_arrows,"moves":moves,"streams_delta":streams_delta,"world_fix":world_fix,"co_meta":co_meta,"stocks":stocks}
json.dump(d,open('day_data.json','w'),ensure_ascii=False,indent=1)
print('written')
