# 💊 Agent + Skill 医药药物警戒（PV）安全监控与合规上报系统

本项目是一个面向医药高合规场景的 **AI Agent 工程实践原型**，采用现代 AI 工程主流的 **「大脑（Agent）与手脚（Skill）分离」** 架构，实现从多渠道病例分诊、MedDRA 医学编码、跨渠道去重到药监局（NMPA/FDA）7/15 日快速上报红线监控的自动化闭环。

---

## 一、 核心架构设计：Agent 与 Skill 分工

```text
mini-pharma-pv/
├── .agents/                        # 【Agent 角色与思维链定义】
│   ├── pv_triage_specialist.md     # Agent A：PV分诊专员（四要素质控、随访追问、SAE判定）
│   └── safety_officer.md           # Agent B：药物安全官（跨渠道去重、法定上报时限预警）
│
├── .skills/                        # 【Skill 标准化能力库】
│   ├── 01_icsr_compliance_rules/   # [法规知识 Skill] ICH E2B 有效病例四要素与 SAE 红线
│   ├── 02_meddra_and_dedup/        # [确定性脚本 Skill] MedDRA PT 医学术语映射 (`process_case.py`)
│   └── 03_signal_aggregator/       # [确定性脚本 Skill] 跨渠道去重与 7/15 日倒计时 (`generate_safety_report.py`)
│
├── workspace/                      # 【业务数据与产出物】
│   ├── call_center/                # 渠道1：患者客服热线记录
│   ├── clinical_sites/             # 渠道2：医院/临床医生上报记录
│   └── regulatory_reports/         # 最终输出的药监局合规汇总报告
│
└── pv_dashboard.py                 # 【可视化监控驾驶舱】面向医药安全官与业务团队的交互看板
```

---

## 二、 快速启动可视化驾驶舱

1. **安装依赖并启动**（在项目根目录终端运行）：
   ```powershell
   pip install streamlit pandas
   streamlit run pv_dashboard.py
   ```
2. **三步核心演示动线：**
   * **多渠道分诊与编码（Tab 1 → Tab 2）：** 展示客服口语描述如何被精准映射为国际标准 **MedDRA 编码**，以及缺失四要素的匿名投诉（`CC002`）如何被拦截并生成随访追问话术。
   * **跨渠道去重与上报预警（Tab 3）：** 点击 **「⚡ 一键全渠道编码、跨渠道去重与监管上报汇总」**，观察系统自动合并跨渠道重复患者（`CS001` 与 `CC001`），并为危及生命 SAE 病例（`CC003`）亮出 **7 日快速上报剩余倒计时**。
   * **合规风控压力测试（左侧边栏）：** 点击 **「🚨 测试1：模拟新增致死级 SAE 病例」** 或 **「⚠️ 测试2：模拟残缺四要素投诉」**，体验系统实时风控拦截；演练完毕点击 **「🔄 一键恢复标准病例库」** 即可秒级复原。
