---
name: icsr_compliance_rules
description: 当需要将非结构化患者投诉或医生反馈转化为标准 ICSR 病例结构时加载此技能。
---
# ICH E2B 药物警戒合规与严重度判定规范

## 1. 有效病例“四要素”铁律（缺一不可）
- **可识别的患者**（姓名缩写、年龄、性别或编号）
- **可识别的报告者**（患者本人、家属、医生、药师等）
- **可疑药品**（明确药品名称，如“泰诺林”或“创新降压药X”）
- **不良事件**（具体症状或体征描述）

## 2. 严重不良事件（SAE）判定红线
符合以下任一情况，必须将 `seriousness` 标记为 `"SAE"`（否则为 `"Non-SAE"`）：
- 导致死亡或危及生命（如过敏性休克、急性肝衰竭、呼吸困难急诊抢救）
- 导致住院治疗或延长住院时间
- 导致永久或显著的残疾/功能丧失

## 3. 输出 JSON 格式规范（`structured_cases.json`）
每条记录必须包含：`case_id`, `patient_key`（如 `F_45_20261201` 用于跨渠道去重）, `reporter_type`, `drug_name`, `raw_symptom`, `seriousness`, `is_valid` (布尔值), `followup_query` (字符串)。
