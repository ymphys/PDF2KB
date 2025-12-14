# PDF2KB – 将你的文献文件夹变为本地知识库

PDF2KB是一个命令行工作流，它可以将任何公开可下载的PDF链接或本地PDF文件利用[MinerU](https://mineru.net/)平台转换成Markdown格式文件，并进一步构建为本地知识库。支持生成文献综述，以及以及**跨文献知识库检索问答**模式。

**主要功能:**
- 本地PDF文件批量构建知识库
- 单一/批量 PDF/URL添加至知识库
- 批量任务状态查询
- 保存了可后续追溯的log文件，方便用户查看每次运行操作细节
- **文献综述生成**：基于知识库聚类主题、生成大纲与草稿，并可选用 RAG 证据微调，使综述严格引用 KB 片段
- **知识库问答**：检索增强问答，可实现跨文献查询

## 安装指南

1. **克隆仓库**
   ```bash
  git clone https://github.com/ymphys/PDF2KB.git
  cd pdf2kb
   ```

2. **创建虚拟环境**
   ```bash
   uv sync
   ```

3. **配置环境变量**
   - `OPENAI_API_KEY` – 默认使用 OpenAI Embedding API，为必填项
   - `DEEPSEEK_API_KEY` – 用于解读文档及知识库问答
   - `MINERU_API_KEY` – 用于上传PDF链接到 MinerU，如果你已经将PDF文件转换为markdown文件，则不需要获取该API key
   - 上述 API KEY 默认直接存储在环境变量中

---

## 使用指南

Mineru API 获取：请至[官方页面](https://mineru.net/apiManage/token)申请。
DeepSeek API 获取：请至[官方页面](https://platform.deepseek.com/api_keys)申请。

### 依赖与存储

- 默认已安装 `chromadb`。若想使用 HuggingFace/BGE 等本地 embedding 模型，请先执行 `uv pip install ".[embeddings]"`。
- 向量库路径默认在 `files>/kb_store`（可通过 `--kb-path` 覆盖）。
- 构建流程自动调用 MinerU 将 PDF/URL 转为 markdown，再执行 chunk → embedding → ChromaDB 入库。

### 构建知识库

```bash
# 新建知识库/已有知识库批量新增文章
uv run pdf2kb kb build ./files/kb_store/PDFs \
  --chunk-size 800 \
  --embedding-model text-embedding-3-large

# 新增文章，输入PDF文件的url
uv run pdf2kb kb build https://arxiv.org/pdf/2510.23348 \
  --chunk-size 800 \
  --embedding-model text-embedding-3-large

# 新增文章，输入PDF文件的路径
uv run pdf2kb kb build ./files/kb_store/newly-added-pdf/2510.22181v1.pdf\
  --chunk-size 800 \
  --embedding-model text-embedding-3-large
```

常用参数：
- `--kb-path`: 指定存储目录（默认：`files/kb_store`）
- `--chunk-size`: Markdown 切片长度（默认 800 字符）
- `--embedding-model`: OpenAI embedding 模型；若使用本地模型，配合 `--provider huggingface`
- `--mineru-model` / `--mineru-timeout`: 复用主流程的 MinerU 配置

### 查看知识库状态

```bash
uv run pdf2kb kb info
```

输出包括持久化路径、切片数量、所用 embedding 模型、最近更新时间等信息，方便确认知识库是否可用。

### 向知识库提问

```bash
uv run pdf2kb kb ask "光前夸克模型有什么优势？" --top-k 6 --save ./files/test_kb/answers/LFQM.md
```

命令会：
1. 对问题向量化并检索最相关的前6个片段
2. 将片段上下文交给 DeepSeek 生成答案
3. 通过 `--save` 可将问答写入 markdown

## 文献综述生成（review）

构建完知识库后，可直接调用 `review` 子命令生成结构化的文献综述。流程包括：

1. **discover_topics**：对知识库的切片向量做 KMeans 聚类，发现核心研究主题。
2. **summarize_topics**：对每个主题的所有片段做 LLM 摘要，形成主题卡片。
3. **generate_outline**：将主题摘要组织为“引言-主体-展望”的综述大纲。
4. **generate_review**：依据大纲和主题证据写出 1200–1500 字的综述草稿。
5. **refine_with_rag（可选）**：对每段草稿再次检索最近似片段，附上证据引用。

### 使用示例

```bash
uv run pdf2kb review \
  --kb-path files/kb_store \
  --clusters 6 \
  --refine \
  --output ./files/test_kb/reviews/review.md
```

命令默认使用 `deepseek-chat`，可通过 `--llm-model` 自定义；大纲/草稿的采样温度分别由 `--outline-temperature` 与 `--draft-temperature` 控制。

| 参数 | 描述 |
| --- | --- |
| `--kb-path` | 指定知识库目录，默认 `files/kb_store` |
| `--clusters` | 主题簇数量（默认为 5）；聚类数会自动受限于已有切片数 |
| `--llm-model` | 控制生成综述所用的 DeepSeek/OpenAI 模型（默认为 `deepseek-chat`） |
| `--outline-temperature` | 综述大纲生成的温度（默认 0.3） |
| `--draft-temperature` | 综述草稿生成的温度（默认 0.4） |
| `--refine` | 追加 RAG 证据，并在草稿段落下方输出“证据支持”列表 |
| `--refine-top-k` | RAG 每段检索的片段数量（默认 3） |
| `--output` | 将主题摘要、大纲、正文保存为 markdown 文件 |

命令执行后，CLI 会直接在终端打印主题摘要、大纲与草稿内容，方便快速复制或继续修改。

---

### kb 子命令一览

| 命令 | 作用 |
| --- | --- |
| `pdf2kb kb info` | 打印当前知识库的统计与配置 |
| `pdf2kb kb build <source>` | 读取本地/远程 PDF 或现有 markdown，构建/更新知识库 |
| `pdf2kb kb ask "question"` | 基于知识库进行检索增强问答，可配合 `--top-k`、`--save` |
| `pdf2kb kb review` | 对知识库进行聚类综述，可配合 `--clusters`、`--refine` |


---

## 注意事项

1. **文件限制**: 单次批量处理最多支持 200 个文件
2. **API密钥**: 确保正确设置 `OPENAI_API_KEY`, `DEEPSEEK_API_KEY` 和 `MINERU_API_KEY` 环境变量
3. **MINERU_API_KEY有效期**: KEY有效期为 14 天
4. **网络要求**: 确保网络连接稳定，处理大量文件时建议使用较长的超时时间

---

## 使用的技术

- **Python 3.12+**
- **MinerU API** – 远程 PDF-to-Markdown 转换
- **Openai/DeepSeek API** – 文本嵌入/聚类/综述/问答

---

## 徽章

[![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://www.python.org/)
[![MinerU](https://img.shields.io/badge/MinerU-API-green)](https://mineru.net/)
[![Openai](https://img.shields.io/badge/OPENAI-API-red)](https://openai.com/)
[![DeepSeek](https://img.shields.io/badge/DeepSeek-API-orange)](https://platform.deepseek.com/)
[![Status](https://img.shields.io/badge/status-active-success)](#project-statusroadmap)

---

## 项目状态 / 开发路线图

- **目前状态:** 持续更新中，目前仅支持通过命令行使用，支持本地文献/在线文档构建知识库，生成综述，自定义问答。
- **已实现功能:**
  - 本地PDF文件批量构架知识库
  - 单一/批量PDF/URL添加进知识库
  - 知识库问答
  - 知识库综述生成
- **未来计划开发:**
  - 更多文档格式支持（docx, md, html）
  - Web UI 开发
  - 集成至个人主页

欢迎您通过 issues 或 pull requests 做出贡献！
