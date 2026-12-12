"""world_cos.json の日本企業に企業グループ grp を一度だけ付ける（既に grp があれば触らない）。"""
import json, sys
p = sys.argv[1] if len(sys.argv) > 1 else "world_cos.json"
C = json.load(open(p, encoding="utf-8"))
RULES = [  # (先頭一致 or 部分一致のキー, グループ名) 上から順に判定
 (("三井住友", "SMBC"), "三井住友系"), (("三菱",), "三菱系"), (("三井",), "三井系"), (("住友",), "住友系"),
 (("トヨタ", "豊田", "デンソー", "アイシン", "ジェイテクト", "日野自動車", "ダイハツ"), "トヨタ系"),
 (("NTT", "ドコモ", "日本電信電話"), "NTT系"), (("ソフトバンク", "LINEヤフー", "PayPay", "アーム"), "ソフトバンク系"),
 (("KDDI", "au "), "KDDI系"), (("楽天",), "楽天系"), (("日立",), "日立系"), (("みずほ",), "みずほ系"),
 (("第一ライフ", "第一生命"), "第一ライフ系"), (("SBI",), "SBI系"),
 (("シティインデックス", "旧村上", "エフィッシモ", "南青山不動産", "レノ"), "旧村上ファンド系"),
 (("日産", "ジヤトコ"), "日産系"), (("ホンダ", "本田"), "ホンダ系"), (("パナソニック",), "パナソニック系"),
 (("ソニー",), "ソニー系"), (("伊藤忠",), "伊藤忠系"), (("丸紅",), "丸紅系"), (("東急",), "東急系"),
 (("セブン",), "セブン&アイ系"), (("イオン",), "イオン系"), (("日本郵政", "日本郵便", "ゆうちょ", "かんぽ"), "日本郵政系"),
 (("NEC",), "NEC系"), (("富士通",), "富士通系"), (("東京電力",), "東京電力系"), (("JR", "旅客鉄道"), "JR系"),
]
n = 0
for name, x in C.items():
    if x.get("c") != "jp" or x.get("grp"): continue
    for keys, g in RULES:
        if any(name.startswith(k) or (len(k) >= 3 and k in name) for k in keys):
            x["grp"] = g; n += 1; break
json.dump(C, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("grp付与", n, Counter(x.get("grp") for x in C.values() if x.get("grp")).most_common())
