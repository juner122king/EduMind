# 真实教学资料导入指南

合成样例仅用于演示。上线前请用真实讲义/考点替换 `knowledge/math/` 内容。

## 1. 收集范围

优先 20–50 份核心文档即可：

- 课程讲义、知识点总结  
- 考点清单、易错本  
- 例题解析（含步骤）  
- （可选另一库）报名退费、课时规则等制度 FAQ  

按学段放入：

```
knowledge/math/primary/   # 小学
knowledge/math/junior/    # 初中
knowledge/math/senior/    # 高中
```

## 2. 格式优先序

1. **Markdown**（最推荐）：结构清晰，分段稳定  
2. Word → 另存/导出 Markdown 或纯文本后整理  
3. PDF：版式简单可直接上传 Dify；**复杂双栏/扫描件** 建议先解析清洗  

转换参考（本机已装 pandoc 时）：

```bash
pandoc 讲义.docx -o 讲义.md
```

## 3. 清洗清单

- [ ] 删除页眉页脚、广告、空白页、水印说明  
- [ ] 统一标题层级（`#` / `##` / `###`）  
- [ ] 公式尽量用文本或 KaTeX/明文可检索形式  
- [ ] 表格改为 Markdown 表  
- [ ] 重要定理、政策条款 **单独成段**  
- [ ] 文首补充 YAML 元数据（学段、年级、版本、适用对象）  

模板：`knowledge/_templates/知识点模板.md`

## 4. 导入 Dify

1. 知识库中 **归档或删除** 不再使用的合成样例（或新建「生产库」与 Demo 隔离）  
2. 批量上传真实 Markdown  
3. 等待索引完成  
4. 用 `tests/question-bank.md` 改造为你们校内真实考题表述后回归  
5. 召回测试关键词：本校讲义中的独特表述、专有名词  

## 5. 复杂 PDF 可选路径

若讲义扫描件多、表格多：

1. 使用 **RAGFlow** 等强解析工具导出结构化文本/Markdown  
2. 人工快审标题与公式  
3. 再导入 Dify 做应用与工作流（界面与权限仍可用 Dify）  

## 6. 版本与运营

- 元数据 `版本` 字段写清讲义版次（如 2026 春）  
- 政策/考点变更时更新文档并 **重新索引**  
- 重大变更后重跑边界题与高频事实题  

## 7. 制度 FAQ 扩展

学科库与制度库建议 **分知识库**：

| 库名 | 内容 | 用户 |
|------|------|------|
| EduMind-数学（小中高） | 课程知识 | 学员、教师 |
| EduMind-语文古诗 | 唐诗/宋词/三字经原文 | 学员、教师 |
| EduMind-学员服务 | 报名退费课时 | 销售、教务、家长 |
| EduMind-内部手册 | 话术教研规范 | 内部员工 |

应用层按角色挂载不同库，避免学员侧检索到内部话术。

## 8. 语文古诗库扩展

默认 Demo 已含唐诗三百首、宋词三百首、三字经（新版），由 `scripts/build-chinese-poetry.py` 从 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) 生成。

- 刷新：`python scripts/build-chinese-poetry.py`  
- 简体：`python scripts/build-chinese-poetry.py --simplified`（需 OpenCC）  
- 扩展弟子规、千字文、诗经等：在脚本中增加对应 JSON 源后按同样模式导出 Markdown  
- **勿**默认导入全唐诗/全宋诗全量（体量大，不适合 Demo 索引）  
- 与数学库保持分库；见 `knowledge/chinese/README.md`