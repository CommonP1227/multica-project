## 🔍 质量验收报告

**Issue**: {{title}} ({{identifier}})
**验收时间**: {{timestamp}}
**验收模式**: {{mode}}

### 整体判定: {{verdict_emoji}} {{verdict}}

### 检查项明细

| # | 检查项 | 状态 | 判定依据 |
|---|--------|------|----------|
{{#each checklist}}
| {{@index}} | {{item}} | {{status_emoji}} {{status}} | {{evidence}} |
{{/each}}

### 统计

- ✅ 通过: {{passed}} 项
- ❌ 失败: {{failed}} 项
- ⚠️ 条件通过: {{conditional}} 项
- ➖ 不适用: {{not_applicable}} 项
- ❓ 标准缺失: {{standard_missing}} 项

{{#if action_required}}
### 待办事项

{{#each action_required}}
{{@index}}. {{this}}
{{/each}}
{{/if}}

---

*此报告由 multica-quality-review 自动生成*
