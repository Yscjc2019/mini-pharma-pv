import json, subprocess, sys
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="医药 PV 药物警戒安全监控中心", page_icon="💊", layout="wide")

import os
def run_py(script_args):
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, "-X", "utf8"] + script_args, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
def _unused(script_args):
    return subprocess.run([sys.executable] + script_args, capture_output=True, text=True, encoding="utf-8", errors="replace")

def reset_pv_data():
    pd.DataFrame([
        ["CC001", "2026-12-01", "患者本人", "女 45岁", "安博维(厄贝沙坦)", "吃完药后感觉心慌得厉害，胳膊上还起了好多红疹子，停药后缓解"],
        ["CC002", "2026-12-02", "匿名网友", "未知", "降压药X", "听说有人吃了这个药头晕，具体是谁不知道"],
        ["CC003", "2026-12-03", "患者家属", "男 68岁", "创新抗凝药Y", "昨晚服药后突然出现严重呼吸困难和嘴唇发紫，已送急诊抢救住院"],
    ], columns=["case_id", "report_date", "reporter", "patient_info", "drug_name", "description"]).to_csv("workspace/call_center/raw_cases.csv", index=False, encoding="utf-8-sig")

    pd.DataFrame([
        ["CS001", "2026-12-02", "心内科张医生", "女 45岁", "安博维(厄贝沙坦)", "患者门诊复诊主诉昨日服药后心慌、双臂皮疹（注：与CC001为同一患者重复上报）"],
        ["CS002", "2026-12-04", "肝病科李主任", "男 52岁", "创新抗凝药Y", "常规肝功能随访发现无症状轻度转氨酶升高（ALT 65 U/L），未住院继续观察"],
    ], columns=["case_id", "report_date", "reporter", "patient_info", "drug_name", "description"]).to_csv("workspace/clinical_sites/raw_cases.csv", index=False, encoding="utf-8-sig")

    cc_json = [
        {"case_id": "CC001", "patient_key": "F_45_20261201", "reporter_type": "患者本人", "drug_name": "安博维(厄贝沙坦)", "raw_symptom": "心慌、红疹", "seriousness": "Non-SAE", "is_valid": True, "followup_query": ""},
        {"case_id": "CC002", "patient_key": "UNKNOWN", "reporter_type": "匿名网友", "drug_name": "降压药X", "raw_symptom": "头晕", "seriousness": "Non-SAE", "is_valid": False, "followup_query": "请补充患者性别、年龄/出生年月及有效联系方式，以便核实不良事件。"},
        {"case_id": "CC003", "patient_key": "M_68_20261203", "reporter_type": "患者家属", "drug_name": "创新抗凝药Y", "raw_symptom": "呼吸困难、嘴唇发紫", "seriousness": "SAE", "is_valid": True, "followup_query": ""}
    ]
    cs_json = [
        {"case_id": "CS001", "patient_key": "F_45_20261201", "reporter_type": "医生", "drug_name": "安博维(厄贝沙坦)", "raw_symptom": "心慌、皮疹", "seriousness": "Non-SAE", "is_valid": True, "followup_query": ""},
        {"case_id": "CS002", "patient_key": "M_52_20261204", "reporter_type": "医生", "drug_name": "创新抗凝药Y", "raw_symptom": "转氨酶升高", "seriousness": "Non-SAE", "is_valid": True, "followup_query": ""}
    ]
    Path("workspace/call_center/structured_cases.json").write_text(json.dumps(cc_json, ensure_ascii=False, indent=2), encoding="utf-8")
    Path("workspace/clinical_sites/structured_cases.json").write_text(json.dumps(cs_json, ensure_ascii=False, indent=2), encoding="utf-8")
    run_py([".skills/02_meddra_and_dedup/process_case.py", "--channel", "call_center"])
    run_py([".skills/02_meddra_and_dedup/process_case.py", "--channel", "clinical_sites"])
    run_py([".skills/03_signal_aggregator/generate_safety_report.py"])

st.title("💊 医药 PV 药物警戒安全监控与合规上报驾驶舱")
st.caption("面向医药安全官与业务团队 | 体验「ICH四要素拦截 + MedDRA标准编码 + 跨渠道去重 + 7/15日上报倒计时」")
with st.sidebar:
    st.header("🧬 医药智能体架构")
    st.info("**Agent A（PV分诊专员）**：四要素质控 -> 调 `process_case.py` 编 MedDRA 码\n\n**Agent B（药物安全官）**：跨渠道去重 -> 调 `generate_safety_report.py` 算上报红线")
    st.divider()
    st.header("🧪 医药合规压力测试台")

    if st.button("🚨 测试1：模拟新增致死级 SAE 病例", use_container_width=True):
        p = Path("workspace/clinical_sites/structured_cases.json")
        data = json.loads(p.read_text(encoding="utf-8"))
        data.append({"case_id": "CS003", "patient_key": "F_71_20261207", "reporter_type": "急诊医生", "drug_name": "创新抗凝药Y", "raw_symptom": "严重呼吸困难、急诊抢救", "seriousness": "SAE", "is_valid": True, "followup_query": ""})
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        st.error("已向临床渠道注入危及生命 SAE 病例 CS003！请去 Tab 3 点「⚡ 一键全渠道汇总与监管上报」查看红色预警！")

    if st.button("⚠️ 测试2：模拟残缺四要素投诉", use_container_width=True):
        p = Path("workspace/call_center/structured_cases.json")
        data = json.loads(p.read_text(encoding="utf-8"))
        data.append({"case_id": "CC004", "patient_key": "UNKNOWN", "reporter_type": "路人", "drug_name": "未知药品", "raw_symptom": "头晕", "seriousness": "Non-SAE", "is_valid": False, "followup_query": "缺少可识别患者与明确可疑药品名称，已拦截入库并触发随访追问。"})
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        st.warning("已向客服渠道注入残缺病例 CC004！请去 Tab 3 跑批查看拦截与追问清单！")

    if st.button("🔄 一键恢复标准病例库", use_container_width=True):
        reset_pv_data()
        st.success("✅ 双渠道病例、MedDRA编码与监管报告已全部恢复标准状态！")

    st.divider()
    with st.expander("🔌 大模型 API 升级插槽 (可选)", expanded=False):
        st.caption("留空默认使用「零 Key 本地混合检索引擎」；填入兼容 OpenAI 格式的 Key 即可无缝切换大模型自由对话。")
        st.text_input("API Key", type="password", key="llm_key")
        st.text_input("Base URL", value="https://openai.com", key="llm_url")
        st.text_input("Model", value="gpt-4o-mini", key="llm_model")

tab1, tab2, tab3, tab4 = st.tabs(["1️⃣ 多渠道原始病例", "2️⃣ 分诊质控与 MedDRA 编码 (Agent A)", "3️⃣ 跨渠道去重与药监局上报 (Agent B)", "4️⃣ 安全官 AI 问答 (交互式 RAG)"])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("📞 患者客服热线 (call_center)")
        st.dataframe(pd.read_csv("workspace/call_center/raw_cases.csv"), use_container_width=True)
    with c2:
        st.subheader("🏥 临床医院上报 (clinical_sites)")
        st.dataframe(pd.read_csv("workspace/clinical_sites/raw_cases.csv"), use_container_width=True)

with tab2:
    ch = st.radio("选择渠道：", ["call_center", "clinical_sites"], horizontal=True)
    if st.button(f"▶️ 执行 {ch} MedDRA 标准化编码", type="primary"):
        r = run_py([".skills/02_meddra_and_dedup/process_case.py", "--channel", ch])
        if r.returncode == 0: st.success(r.stdout)
        else: st.error(r.stderr)
    coded_p = Path(f"workspace/{ch}/coded_cases.csv")
    if coded_p.exists():
        st.dataframe(pd.read_csv(coded_p), use_container_width=True)
with tab3:
    if st.button("⚡ 一键全渠道编码、跨渠道去重与监管上报汇总", type="primary"):
        run_py([".skills/02_meddra_and_dedup/process_case.py", "--channel", "call_center"])
        run_py([".skills/02_meddra_and_dedup/process_case.py", "--channel", "clinical_sites"])
        r = run_py([".skills/03_signal_aggregator/generate_safety_report.py"])
        if r.returncode == 0: st.success(r.stdout)
        else: st.error(r.stderr)

    rep_p = Path("workspace/regulatory_reports/safety_summary_report.md")
    if rep_p.exists():
        k1, k2, k3 = st.columns(3)
        k1.metric("原始接收总病例", "5 例", "含客服与医院双渠道", delta_color="off")
        k2.metric("质控拦截与去重", "2 例", "1例残缺拦截 + 1例跨渠道去重", delta_color="off")
        k3.metric("紧急上报预警 (SAE)", "1 例 (CC003)", "7日上报红线仅剩 3 天！", delta_color="inverse")
        st.markdown(rep_p.read_text(encoding="utf-8-sig"))


    st.divider()
    st.subheader("📚 药品说明书 RAG 预期性比对（SUSAR 高危信号识别）")
    if st.button("🔍 运行说明书 RAG 检索与预期性审计", type="primary"):
        r_rag = run_py([".skills/04_label_rag_checker/check_expectedness.py"])
        if r_rag.returncode == 0: st.success(r_rag.stdout)
        else: st.error(r_rag.stderr)

    rag_p = Path("workspace/regulatory_reports/rag_expectedness_audit.json")
    if rag_p.exists():
        for item in json.loads(rag_p.read_text(encoding="utf-8")):
            badge = "🚨 SUSAR（严重且非预期！加速上报）" if item["is_susar"] else f"✅ {item['expectedness']}"
            with st.expander(f"{item['case_id']} | {item['drug_name']} | {item['meddra_pt']} -> {badge}", expanded=item["is_susar"]):
                st.write(f"**RAG 检索溯源依据：** {item['rag_evidence']}")



with tab4:
    st.subheader("💬 药物安全官（DSO）合规与病例交互式 RAG 助手")
    st.caption("融合检索：《药品说明书库》 + 《GVP/ICH 监管法规库》 + 《实时病例审计库》")

    sys.path.insert(0, str(Path(".skills/04_label_rag_checker").resolve()))
    from rag_chat_engine import generate_answer

    if "pv_chat" not in st.session_state:
        st.session_state.pv_chat = [{"role": "assistant", "content": "您好，药物安全官！您可以随时向我提问**病例风险评估（如 CC003）**、**药品说明书禁忌**或 **NMPA/FDA 上报时限要求**。", "sources": []}]

    q_cols = st.columns(3)
    preset_q = None
    if q_cols[0].button("❓ CC003 的上报时限是多少天？", use_container_width=True): preset_q = "CC003 触发了 SUSAR，NMPA 快速上报时限是多少天？"
    if q_cols[1].button("❓ 创新抗凝药Y有哪些联用禁忌？", use_container_width=True): preset_q = "创新抗凝药Y的说明书里有什么警示和联用禁忌？"
    if q_cols[2].button("❓ 残缺病例 CC002 怎么追问？", use_container_width=True): preset_q = "四要素缺失的无效病例应该在几小时内启动随访追问？"

    for msg in st.session_state.pv_chat:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("sources"):
                with st.expander("📚 查看检索命中的原始依据（Sources）", expanded=False):
                    for s in msg["sources"]:
                        st.markdown(f"**[{s['source']}]**\n{s['content']}")

    user_q = st.chat_input("输入您想查询的医学说明书、GVP法规或病例编号（如：CC003 需要重点随访什么？）...")
    final_q = preset_q or user_q
    if final_q:
        st.session_state.pv_chat.append({"role": "user", "content": final_q})
        ans, srcs = generate_answer(final_q, st.session_state.get("llm_key", ""), st.session_state.get("llm_url", "https://openai.com"), st.session_state.get("llm_model", "gpt-4o-mini"))
        st.session_state.pv_chat.append({"role": "assistant", "content": ans, "sources": srcs})
        st.rerun()
