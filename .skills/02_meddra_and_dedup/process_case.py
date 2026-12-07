import argparse, csv, json, sys
from pathlib import Path

MEDDRA_DICT = {
    "心慌": "10033557 | 心悸 (Palpitations)",
    "红疹": "10037844 | 皮疹 (Rash)",
    "皮疹": "10037844 | 皮疹 (Rash)",
    "头晕": "10013573 | 头晕 (Dizziness)",
    "呼吸困难": "10013968 | 呼吸困难 (Dyspnoea)",
    "嘴唇发紫": "10011703 | 发绀 (Cyanosis)",
    "转氨酶升高": "10044278 | 转氨酶升高 (Transaminases increased)"
}

def map_meddra(symptom):
    matched = [v for k, v in MEDDRA_DICT.items() if k in symptom]
    return "; ".join(matched) if matched else "99999999 | 待人工医学编码 (Unmapped)"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", required=True)
    args = parser.parse_args()
    base = Path("workspace") / args.channel
    in_file = base / "structured_cases.json"
    if not in_file.exists():
        print(f"ERR_MISSING: 找不到 {in_file}"); sys.exit(1)
    cases = json.loads(in_file.read_text(encoding="utf-8-sig"))
    out_file = base / "coded_cases.csv"
    with open(out_file, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "patient_key", "drug_name", "raw_symptom", "meddra_pt", "seriousness", "is_valid", "followup_query"])
        valid_cnt, sae_cnt = 0, 0
        for c in cases:
            is_v = bool(c.get("is_valid", False))
            if is_v: valid_cnt += 1
            if c.get("seriousness") == "SAE" and is_v: sae_cnt += 1
            pt = map_meddra(c.get("raw_symptom", "")) if is_v else "N/A (无效病例拦截)"
            w.writerow([c.get("case_id"), c.get("patient_key"), c.get("drug_name"), c.get("raw_symptom"), pt, c.get("seriousness"), is_v, c.get("followup_query", "")])
    print(f"SUCCESS: 渠道 [{args.channel}] 处理完毕！总病例 {len(cases)} 例，有效 {valid_cnt} 例，触发 SAE 严重预警 {sae_cnt} 例。")

if __name__ == "__main__":
    main()
