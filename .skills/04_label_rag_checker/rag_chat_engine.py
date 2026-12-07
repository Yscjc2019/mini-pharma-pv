import json, urllib.request
from pathlib import Path

def search_knowledge_and_cases(query: str):
    sources = []
    # 1. 检索药品说明书与GVP法规切片
    kb_files = [
        ("药品说明书知识库", ".skills/04_label_rag_checker/drug_labels_kb.md"),
        ("GVP与ICH法规指南", ".skills/04_label_rag_checker/gvp_regulations_kb.md")
    ]
    keywords = [w for w in ["安博维", "厄贝沙坦", "抗凝药", "心悸", "皮疹", "呼吸困难", "发绀", "转氨酶", "CYP3A4", "SUSAR", "SAE", "时限", "7", "15", "随访", "追问", "四要素", "CC001", "CC002", "CC003", "CS001", "CS002"] if w in query]

    for title, fpath in kb_files:
        p = Path(fpath)
        if p.exists():
            blocks = [b.strip() for b in p.read_text(encoding="utf-8-sig").split("## ") if b.strip()]
            for b in blocks[1:]:
                score = sum(1 for k in keywords if k in b)
                if score > 0 or not keywords:
                    sources.append({"source": title, "score": score, "content": "## " + b})

    # 2. 检索实时病例库与审计结果
    audit_p = Path("workspace/regulatory_reports/rag_expectedness_audit.json")
    if audit_p.exists():
        for item in json.loads(audit_p.read_text(encoding="utf-8")):
            txt = f"病例 {item['case_id']}（渠道:{item['channel']}）：药品={item['drug_name']}，术语={item['meddra_pt']}，严重度={item['seriousness']}，预期性={item['expectedness']}，SUSAR={item['is_susar']}。依据：{item['rag_evidence']}"
            score = 3 if item["case_id"] in query else (1 if item["is_susar"] and ("SUSAR" in query or "风险" in query or "预警" in query) else 0)
            if score > 0:
                sources.append({"source": f"实时病例审计库 ({item['case_id']})", "score": score, "content": txt})

    sources.sort(key=lambda x: x["score"], reverse=True)
    return sources[:4]

def call_llm_with_rag(query: str, context: str, api_key: str, base_url: str, model: str):
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是资深药物安全官(DSO)。严格基于提供的【检索溯源上下文】回答问题，引用依据并保持严谨合规。"},
            {"role": "user", "content": f"【检索溯源上下文】：\n{context}\n\n【安全官提问】：{query}"}
        ],
        "temperature": 0.2
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]

def generate_answer(query: str, api_key: str = "", base_url: str = "https://openai.com", model: str = "gpt-4o-mini"):
    sources = search_knowledge_and_cases(query)
    context = "\n\n".join([f"[{s['source']}]\n{s['content']}" for s in sources]) if sources else "未检索到直接匹配的切片。"
    if api_key.strip():
        try:
            ans = call_llm_with_rag(query, context, api_key.strip(), base_url, model)
            return ans, sources
        except Exception as e:
            return f"⚠️ 大模型接口调用失败（已自动降级为本地混合检索）：{e}\n\n**本地检索汇总：**\n{context}", sources
    # 零Key智能检索组装回复
    if not sources:
        return "未在当前药品说明书和 GVP 法规库中检索到直接匹配条款。建议输入具体药品名（如**创新抗凝药Y**）、病例编号（如 **CC003**）或合规关键词（如 **SUSAR上报时限**、**随访追问**）。", []
    reply = f"基于知识库与实时病例库的检索结果，为您整理合规分析如下：\n\n"
    for idx, s in enumerate(sources[:2], 1):
        reply += f"**{idx}. 依据来源【{s['source']}】：**\n{s['content']}\n\n"
    reply += "💡 *提示：当前运行于「零 Key 本地混合检索模式」，如需启用自由深度推理，可在左侧边栏填入大模型 API Key。*"
    return reply, sources
