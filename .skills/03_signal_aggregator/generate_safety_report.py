import csv, sys
from datetime import date, datetime, timedelta
from pathlib import Path

def read_coded(channel):
    p = Path("workspace") / channel / "coded_cases.csv"
    if not p.exists():
        print(f"ERR_MISSING: 缺少 {p}"); sys.exit(1)
    with open(p, "r", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
        for r in rows: r["channel"] = channel
        return rows

def read_report_dates(channel):
    p = Path("workspace") / channel / "raw_cases.csv"
    if not p.exists():
        print(f"ERR_MISSING: 缺少 {p}"); sys.exit(1)
    with open(p, "r", encoding="utf-8-sig") as f:
        return {r["case_id"]: r.get("report_date", "") for r in csv.DictReader(f)}

def main():
    all_rows = read_coded("call_center") + read_coded("clinical_sites")
    report_dates = {
        channel: read_report_dates(channel)
        for channel in ("call_center", "clinical_sites")
    }
    valid_unique = {}
    duplicates = []
    invalid_followups = []

    for r in all_rows:
        if r.get("is_valid") != "True":
            invalid_followups.append(r)
            continue
        pkey = r.get("patient_key", "").strip()
        if pkey in valid_unique:
            duplicates.append((r["case_id"], r["channel"], pkey, valid_unique[pkey]["case_id"]))
        else:
            r["report_date"] = report_dates[r["channel"]].get(r["case_id"], "")
            valid_unique[pkey] = r

    lines = [
        "# 药监局（NMPA/FDA）药物警戒周期性安全汇总与紧急上报预警报告",
        "",
        "## 一、 跨渠道病例质控与去重摘要",
        f"- **原始接收总病例数**：{len(all_rows)} 例",
        f"- **无效/缺失四要素拦截数**：{len(invalid_followups)} 例（已触发随访追问）",
        f"- **跨渠道重复病例剔除数**：{len(duplicates)} 例",
        f"- **最终纳入监管统计有效独立病例**：**{len(valid_unique)} 例**",
        ""
    ]

    if duplicates:
        lines.append("### 🔄 已自动合并的跨渠道重复病例（防止数据虚高）")
        for dup_id, ch, pk, orig_id in duplicates:
            lines.append(f"- 病例 `{dup_id}`（来源：`{ch}`，患者识别码 `{pk}`）与已入库病例 `{orig_id}` 判定为同一患者事件，已自动去重合并。")
        lines.append("")

    lines.extend([
        "## 二、 监管上报时限与严重不良事件（SAE）预警清单",
        "| 病例编号 | 来源渠道 | 患者标识 | 可疑药品 | MedDRA 标准术语 | 严重程度 | 药监局法定上报时限 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"
    ])

    for pk, r in valid_unique.items():
        is_sae = r.get("seriousness") == "SAE"
        timeline = "📋 纳入定期安全性更新报告（PSUR）"
        if is_sae:
            try:
                received_date = datetime.strptime(r["report_date"], "%Y-%m-%d").date()
                elapsed = (date.today() - received_date).days
                day_7_left = 7 - elapsed
                day_15_left = 15 - elapsed
                life_threatening = "呼吸困难" in r.get("raw_symptom", "") and "抢救" in r.get("raw_symptom", "")
                if life_threatening:
                    deadline = received_date + timedelta(days=7)
                    deadline_15 = received_date + timedelta(days=15)
                    urgency = f"🚨 **危及生命：适用7日内快速上报，截至 {date.today().isoformat()} 剩余 {max(day_7_left, 0)} 日（期限 {deadline.isoformat()}）；15日一般时限剩余 {max(day_15_left, 0)} 日（期限 {deadline_15.isoformat()}）**"
                else:
                    deadline = received_date + timedelta(days=15)
                    urgency = f"🚨 **SAE：15日内快速上报；截至 {date.today().isoformat()} 剩余 {max(day_15_left, 0)} 日（期限 {deadline.isoformat()}）**"
                timeline = urgency
            except ValueError:
                timeline = "🚨 **SAE：快速上报；首次获知日期缺失或格式无效，须核实后确认倒计时**"
        meddra = r["meddra_pt"].replace("|", r"\|")
        lines.append(f"| {r['case_id']} | {r['channel']} | {pk} | {r['drug_name']} | {meddra} | **{r['seriousness']}** | {timeline} |")

    if invalid_followups:
        lines.extend(["", "## 三、 待随访追问的残缺病例（ICSR 四要素缺失）"])
        for r in invalid_followups:
            lines.append(f"- **`{r['case_id']}`（{r['channel']}）**：缺失关键要素，已拦截入库。**建议追问话术**：{r['followup_query']}")

    out = Path("workspace/regulatory_reports/safety_summary_report.md")
    out.write_text("\n".join(lines), encoding="utf-8-sig")
    print(f"SUCCESS: 监管安全汇总报告已生成至 {out}，独立有效病例 {len(valid_unique)} 例，去重 {len(duplicates)} 例。")

if __name__ == "__main__":
    main()
