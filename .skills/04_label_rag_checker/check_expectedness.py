import csv, json, re
from pathlib import Path

def load_kb():
    kb_text = Path(".skills/04_label_rag_checker/drug_labels_kb.md").read_text(encoding="utf-8-sig")
    sections = {}
    current_drug = None
    for line in kb_text.splitlines():
        if line.startswith("## 药品名称："):
            current_drug = line.replace("## 药品名称：", "").strip()
            sections[current_drug] = []
        elif current_drug and line.strip():
            sections[current_drug].append(line.strip())
    return {k: "\n".join(v) for k, v in sections.items()}

def retrieve_and_judge(drug, symptom_text, kb):
    doc = kb.get(drug, "")
    if not doc:
        return "Unknown（未收录说明书）", "知识库中未检索到该药品说明书切片"
    # 提取【已知不良反应】切片进行RAG证据比对
    known_line = ""
    for line in doc.splitlines():
        if "【已知不良反应】" in line:
            known_line = line
            break
    # 提取症状关键词（去除括号与编号）
    clean_terms = [t.strip() for t in re.split(r"[、，,;；()（）|0-9a-zA-Z\s]+", symptom_text) if len(t.strip()) >= 2]
    matched_terms = [t for t in clean_terms if t in known_line]
    if matched_terms:
        return "Expected（说明书已知）", f"命中说明书切片：{known_line}（匹配特征：{', '.join(matched_terms)}）"
    return "Unexpected（说明书未载明/非预期）", f"检索《{drug}》说明书【已知不良反应】未发现相关记载：{known_line}"

def main():
    kb = load_kb()
    rows = []
    for ch in ["call_center", "clinical_sites"]:
        p = Path("workspace") / ch / "coded_cases.csv"
        if p.exists():
            with open(p, "r", encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    if r.get("is_valid") == "True":
                        r["channel"] = ch
                        rows.append(r)

    results = []
    susar_cnt = 0
    for r in rows:
        status, evidence = retrieve_and_judge(r["drug_name"], r["raw_symptom"] + " " + r["meddra_pt"], kb)
        is_susar = (r["seriousness"] == "SAE") and ("Unexpected" in status)
        if is_susar:
            susar_cnt += 1
        results.append({
            "case_id": r["case_id"],
            "channel": r["channel"],
            "drug_name": r["drug_name"],
            "meddra_pt": r["meddra_pt"],
            "seriousness": r["seriousness"],
            "expectedness": status,
            "is_susar": is_susar,
            "rag_evidence": evidence
        })

    out = Path("workspace/regulatory_reports/rag_expectedness_audit.json")
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SUCCESS: 说明书 RAG 预期性比对完成！共审计 {len(results)} 例有效病例，检出 SUSAR（严重且非预期）高危信号 {susar_cnt} 例。")

if __name__ == "__main__":
    main()
