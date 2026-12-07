---
name: meddra_and_dedup
description: 当 structured_cases.json 生成后，调用此技能执行标准 MedDRA PT 医学术语映射与基础校验。
---
# MedDRA 医学术语标准化与质控引擎
在项目根目录下运行：
`python .skills/02_meddra_and_dedup/process_case.py --channel <渠道名>`
例如：`python .skills/02_meddra_and_dedup/process_case.py --channel call_center`
