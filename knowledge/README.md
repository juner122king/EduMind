# 知识库规范（EduMind）

## 目录约定

```
knowledge/
├── math/
│   ├── 00-index.md          # 总目录与学段映射
│   ├── primary/             # 小学
│   ├── junior/              # 初中
│   └── senior/              # 高中
├── chinese/                 # 语文古诗 / 蒙学（见 chinese/README.md）
│   ├── 00-index.md
│   ├── poetry/tang300/      # 唐诗三百首
│   ├── poetry/song300/      # 宋词三百首
│   └── mengxue/sanzijing/   # 三字经
└── _templates/              # 真实文档模板
```

- **学段代码（数学）**：`primary` = 小学，`junior` = 初中，`senior` = 高中  
- **语文古诗**：由 `scripts/build-chinese-poetry.py` 从 [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) 生成；与数学 **分库** 导入 Dify  
- 文件名用中文主题即可，保持简短、可检索  
- 上传数学库时建议上传整个 `math/` 树；语文库上传整个 `chinese/` 树
## 元数据（文件头 YAML）

每个知识点 Markdown 建议包含：

```yaml
---
学科: 数学
学段: 小学   # 小学 | 初中 | 高中
年级: 五年级
章节: 分数的加减
版本: demo-2026.07
适用对象: 学员, 教师
---
```

## 正文结构（利于分段与召回）

推荐层级：

```markdown
# 主题名称

## 定义
## 公式 / 法则
## 常见题型
## 易错点
## 小结
```

- 重要概念、政策、公式 **单独成段**，不要挤在超长段落里  
- 表格用 Markdown 表格  
- 删除页眉页脚、广告、空白页  
- 标题层级统一，避免跳级（如 `#` 后直接 `###`）

## 替换为真实文档

见 [docs/import-real-docs.md](../docs/import-real-docs.md)。优先 Markdown；复杂 PDF 先清洗或经 RAGFlow 解析。
