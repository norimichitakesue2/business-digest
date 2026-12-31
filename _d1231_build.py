import json
exec(open('_d1231_n1.py').read());exec(open('_d1231_n2.py').read());exec(open('_d1231_n3.py').read())
d={"date_label":"2026年12月31日（木）","date_iso":"2026-12-31","note":note,"flow":flow,"masterflow":masterflow,"trends":trends,"news":news,"companies":companies,"preds":preds,"deeps":deeps,"story_map":story_map,"stories_delta":stories_delta,"sectors_delta":sectors_delta,"world_arrows":world_arrows,"moves":moves,"streams_delta":streams_delta,"co_meta":co_meta,"stocks":stocks}
json.dump(d,open('day_data.json','w'),ensure_ascii=False,indent=1)
print('ok',len(news))
