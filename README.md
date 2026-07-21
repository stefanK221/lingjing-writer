# 灵境编剧台

“灵境编剧台”是面向游戏剧情策划和独立开发者的 AI 剧情脉络原型生成器。它帮助用户把模糊创意整理为因果连贯、可编辑、可检查并可导出的故事策划案。

本项目选择验证一条单线故事创作路径，而不是实现完整小说写作或复杂分支剧情树：创意输入 → 设定确认 → 脉络生成 → 局部修改 → 总览检查 → 文件导出。

当前版本支持：

1. 输入题材，组合多个内置或自定义主题、氛围与原创想法。
2. 从中文结局方向中选择，并指定 1–5 名主要 NPC。
3. 使用本地 Qwen 生成可编辑的世界观、主角和 NPC 设定。
4. 根据确认后的设定生成开头、2–4 个主要事件和固定结局。
5. 在任一事件原文旁直接修改，并让 AI 仅重写其后事件与结局。
6. 总览时间线、人物弧光，以及每条伏笔的埋设和回收位置。
7. 使用本地 AI 检查角色、因果、规则和伏笔一致性。
8. 导出适合阅读的 Markdown 策划案和可供程序继续处理的 JSON 项目文件。

Mock 模式仅作为无模型时的页面流程备用，默认使用真实本地 AI。

## AI 模型与使用方式

当前真实 AI 路径使用阿里巴巴通义千问团队发布的开源模型 `Qwen2.5-7B-Instruct`，量化文件为 `Q4_K_M GGUF`，通过 Ollama 在本机完成推理。应用内模型名为 `lingjing-qwen:latest`。

模型权重不包含在本 Git 仓库中。请根据 Qwen 模型页面的许可证和使用条款使用模型。本项目不是阿里云官方产品，也不代表阿里云或 Qwen 团队。

### 为什么当前版本没有 API Key

当前版本调用的是本机 Ollama，而不是阿里云百炼 API，因此：

- 不需要 API Key。
- 不产生按 Token 收取的云端 API 费用。
- 故事内容不会因为本应用主动调用云端 API 而上传，但会消耗本机显卡、内存和电力。

如果后续增加 OpenAI 兼容云端 API，应将真实密钥放在系统环境变量或部署平台的 Secrets 中。不要把密钥写进 Python、README、截图、录屏或提交到 GitHub。例如未来可以约定以下变量名：

```text
LINGJING_API_KEY=在本机或部署平台中填写真实值
LINGJING_BASE_URL=服务商提供的兼容接口地址
LINGJING_MODEL=服务商提供的模型名称
```

仓库中只能提交不含真实值的 `.env.example`。当前代码尚未实现云端 API 引擎，所以不要在项目说明中把它写成“已经支持”。

## 本机模型位置

Ollama、模型和运行配置集中放在：

```text
D:\LingjingAI\Ollama\
├── app\             # Ollama 程序
├── config-home\     # 身份配置和日志
├── models\          # Ollama 模型数据
├── models-source\   # 原始 GGUF 模型
└── installer\       # 官方安装包
```

## 运行应用

双击项目目录中的 `run_app.bat`，或在 PowerShell 执行：

```powershell
cd "C:\Users\22930\Documents\Codex\2026-07-20\new-chat"
D:\Anaconda3\python.exe -m streamlit run app.py
```

浏览器通常会自动打开 `http://localhost:8501`。应用会自动连接或启动 D 盘中的 Ollama。第一次生成需要把模型加载到显存，通常比后续生成更慢。

如果缺少 Python 依赖，先执行：

```powershell
D:\Anaconda3\python.exe -m pip install -r requirements.txt
```

## 运行测试

单元测试不会调用真实模型，也不会产生长时间推理：

```powershell
cd "C:\Users\22930\Documents\Codex\2026-07-20\new-chat"
D:\Anaconda3\python.exe -m unittest discover -s tests -v
```

语法检查：

```powershell
D:\Anaconda3\python.exe -m compileall app.py src tests
```

## 项目结构

```text
new-chat/
├── app.py
├── run_app.bat
├── requirements.txt
├── src/lingjing_writer/
│   ├── models.py
│   ├── generation_service.py
│   ├── exporters.py
│   ├── ollama_engine.py
│   └── mock_engine.py
└── tests/
    ├── test_exporters.py
    ├── test_generation_service.py
    └── test_mock_engine.py
```

## 完成边界

真实可用：本地 Qwen 生成、结构化设定与脉络、事件级后续重写、一致性检查、Markdown/JSON 导出。

备用演示：Mock 模式只用于没有模型时走通页面流程，生成内容是固定模板，界面中有明确标识。

尚未完成：云端 API、项目文件重新导入、长期持久化、撤销历史、复杂分支剧情和多人协作。

## 提交到 GitHub

首次提交前确认 `.gitignore` 已排除虚拟环境、缓存、模型权重、输出文件和密钥，然后在项目目录执行：

```powershell
cd "C:\Users\22930\Documents\Codex\2026-07-20\new-chat"
git init
git add .
git status
git commit -m "feat: build Lingjing AI story planning prototype"
git branch -M main
git remote add origin https://github.com/你的用户名/lingjing-writer.git
git push -u origin main
```

执行 `git add .` 后必须先查看 `git status`。提交列表中不应出现 `.env`、`secrets.toml`、`.venv`、GGUF 模型文件或 API Key。如果密钥曾经被提交过，仅从最新文件删除是不够的，应立即在服务商控制台作废并重新创建密钥。
