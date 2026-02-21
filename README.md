# picturebook-parenting-prompt

一个独立的 Skill 仓库（与 Coze skill 解耦），用于把“儿童发展/育儿方法”转成可复用知识卡，并基于主题与要求生成可直接用于 Seedream 的单页绘本 Prompt。

## 目标

- 输入：用户主题、页数、受众年龄、风格要求、约束条件
- 过程：检索/引用技能卡（Technique Cards）并进行可视化映射
- 输出：每一页的高质量 Prompt（可直接用于 Seedream）

## 目录结构

- `SKILL.md`：技能触发条件、工作流、输出契约
- `references/technique-cards/`：技能卡与模板
- `references/indices/`：书籍索引、技能卡索引
- `references/age-bands.md`：年龄段设计基线
- `references/visual-mapping.md`：育儿方法到视觉语言映射
- `references/seedream45-prompt-rules.md`：Prompt 组装规则
- `assets/output-template.md`：标准输出模板
- `scripts/ingest_books.py`：将结构化卡片导入知识库
- `scripts/score_prompt.py`：对 Prompt 做启发式评分

## 快速开始

### 1) 校验 skill 结构

```bash
python3 /home/ops17022/.codex/skills/.system/skill-creator/scripts/quick_validate.py \
  /home/ops17022/.agents/skills/picturebook-parenting-prompt
```

### 2) 导入技能卡（可复用知识）

准备 `cards.json`（JSON 数组），然后执行：

```bash
python3 scripts/ingest_books.py \
  --book-slug child-cognition-design \
  --book-title "儿童认知发展下的绘本设计研究" \
  --author "李雁冰" \
  --source-type pdf \
  --cards-file ./cards.json
```

### 3) 评分一个生成结果（可选）

```bash
python3 scripts/score_prompt.py \
  --prompt-file ./prompt.txt \
  --child-age 5 \
  --objective "emotion coaching" \
  --cited-technique TC-DEMO-001 \
  --cited-technique TC-DEMO-002
```

## 典型用法（对话层）

- “基于‘出生的太阳’，生成 10 页绘本 Prompt，面向 4-6 岁，暖色水彩风。”
- “优先使用已保存的技能卡；若信息不足，允许受控推断并标注推断说明。”

## 输出约定

固定先输出 `request_profile`（无论用户是否提供完整参数）：

- `applicable_age_months`（适用月龄）
- `image_count`（组图数量）
- `theme`（主题）
- `style`（风格）
- `inferred_fields`（哪些字段是自动补全）
- `inference_basis`（自动补全依据）

然后输出 `pages` 列表，每页建议字段：

- `page_no`
- `prompt_cn`
- `source_grounding`（引用的技能卡 ID 与来源位置）
- `safety_and_age_check`
- `revision_suggestions`

## 说明

- 本仓库为独立 Skill 仓库，不依赖 Coze workflow。
- 当前 focus 是“生成 Prompt 到位”，不包含图像实际生成调用。
