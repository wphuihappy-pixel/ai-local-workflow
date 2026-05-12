# Technology Stack

## Architecture

CLI + Web 仪表盘混合架构，无中心化后端——各组件独立部署，通过 Git 和 API 松耦合：

```
[Claude Code] → [cc-sdd 规划] → [Composio AO 执行] → [Coolify 部署]
                                                              ↓
[Crawl4AI + SearXNG 研究] ←──────────────┘      [n8n + Postiz 营销]
```

## Core Technologies

- **Agent 引擎**：Claude Code (Anthropic)，唯一 AI 引擎，SWE-Bench Verified 80.9%
- **规划层**：cc-sdd v3.0.2，需求分析→设计→原子任务拆解
- **执行层**：Composio AO v0.2.2，30 Agent 并行，worktree 隔离，CI 自愈
- **脚本语言**：Python 3.13+，桥接和自动化脚本
- **网页检索**：Crawl4AI v0.8.6（深度爬取）+ SearXNG（元搜索，Docker）
- **自动部署**：Coolify（Apache 2.0），Git webhook 触发
- **营销自动化**：n8n（工作流引擎）+ Postiz（内容排期）
- **基础设施**：Docker + Git + VPS (Hetzner 4GB ~$6/月)

## Key Libraries

- **bridge.py**：零外部依赖（仅 stdlib + argparse），解析 cc-sdd tasks.md 并生成 GitHub Issues
- **pytest**：测试框架，pytest-cov 覆盖率
- **cc-sdd**：Kiro 风格 Spec-Driven Development，Spec 管理 + Agent 编排

## Development Standards

### Type Safety
- Python 脚本使用类型注解（PEP 8 + type hints）
- 所有函数签名标注参数和返回类型

### Code Quality
- 文件 200-400 行，最大 800 行
- 函数 <50 行
- 命名：PascalCase 类，snake_case 函数/变量，UPPER_SNAKE_CASE 常量

### Testing
- pytest，AAA 模式（Arrange-Act-Assert）
- 最低 80% 覆盖率（pytest-cov）
- TDD 强制：RED → GREEN → IMPROVE

## Development Environment

### Required Tools
- Python 3.13+
- Node.js 20+（cc-sdd, Composio AO）
- Docker Desktop（SearXNG, n8n, Coolify）
- Git

### Common Commands
```bash
# Test: python -m pytest tests/ --cov=scripts/bridge --cov-branch
# Bridge dry-run: python scripts/bridge.py tasks.md --dry-run
# Bridge JSON: python scripts/bridge.py tasks.md --json
# cc-sdd: npx cc-sdd@latest
# Composio: ao start
```

## Key Technical Decisions

| Decision | Rationale |
|----------|-----------|
| Claude Code 唯一引擎 | SWE-Bench 最高分，cc-sdd/Composio 原生兼容，用户已熟练 |
| cc-sdd + Composio AO | 前者强规划（原子拆解/边界/依赖），后者强执行（并行/worktree/自愈），互补不重叠 |
| Python bridge（非 Node） | 用户 Python 更熟练，stdlib 足够无需 npm 依赖 |
| 自托管全组件 | 除 Claude Code 外全部免费开源，月成本可控在 $110-210 |
| worktree 隔离 | Composio AO 的 Git worktree 机制 + Boundary 标注防止文件冲突 |

---
_文档标准与模式，非依赖清单_
