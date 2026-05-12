# Project Structure

## Organization Philosophy

**按功能/领域组织**，非按类型。核心原则：高内聚、低耦合、大文件拆分。

```
.kiro/         规约驱动开发（specs + steering）
docs/          产品文档和外部设计文档
scripts/       自动化和桥接脚本（Python）
tests/         测试套件（pytest）
.claude/       Claude Code 技能和本地配置
```

## Directory Patterns

### Kiro Specs & Steering (`.kiro/`)
**Location**: `.kiro/`
**Purpose**: Spec-Driven Development 核心——steering 是项目级持久记忆，specs 是单个功能的开发规约
**Pattern**:
- `steering/` — 项目级规则和上下文（product.md, tech.md, structure.md + 自定义）
- `specs/` — 单个功能的完整规约（requirements.md, design.md, tasks.md, research.md）
- `settings/templates/` — 只读模板，元数据，不写入 steering

### Documentation (`docs/`)
**Location**: `docs/`
**Purpose**: 对外产品文档、设计规格说明书
**Example**: `docs/PRODUCT_SPEC.md` — 完整的产品规格说明书

### Scripts (`scripts/`)
**Location**: `scripts/`
**Purpose**: 自动化和桥接脚本，单一职责
**Pattern**: 每个脚本独立可执行，零或极少外部依赖
**Example**: `scripts/bridge.py` — cc-sdd tasks.md → GitHub Issues

### Tests (`tests/`)
**Location**: `tests/`
**Purpose**: pytest 测试套件，按被测模块组织
**Pattern**:
- `tests/test_*.py` — 测试文件，文件名为 `test_` + 被测模块名
- `tests/fixtures/` — 测试数据文件

### Claude Code Skills (`.claude/`)
**Location**: `.claude/skills/`
**Purpose**: Kiro 风格 Spec-Driven Development 技能定义，每个技能一个子目录含 SKILL.md

## Naming Conventions

- **Python 文件**：snake_case（`bridge.py`, `test_bridge.py`）
- **测试函数**：`test_` 前缀 + 描述性名称（`test_parses_sample_fixture_correctly`）
- **测试类**：PascalCase + `Test` 前缀（`TestParseTasks`, `TestGenerateLabels`）
- **Markdown 文档**：小写 + 连字符或下划线（`product.md`, `PRODUCT_SPEC.md`）
- **目录**：小写，描述性（`scripts/`, `tests/`, `docs/`）

## Code Organization Principles

- **单一职责**：一个脚本做一件事，用 CLI flags 切换行为而非多脚本
- **不可变性**：函数返回新对象，不修改入参
- **错误显式**：在系统边界验证，不静默吞异常
- **stdlib 优先**：能不用外部依赖就不用（bridge.py 零额外依赖）
- **类型注解**：所有 Python 函数签名带 type hints

---
_文档模式，非目录树。遵循已有模式的新文件不需要更新本文档_
