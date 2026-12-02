# agent-learning-notes

DeepSeek 用户产品 PM 的 LLM / Agent 学习记录。每两周一篇，都是**亲手跑过的实验**，不是读书笔记。

| 周 | 主题 | 笔记 |
|---|---|---|
| 第 1–2 周 | LLM API 地基：调用、流式、参数、tool use、计费 | [我摸过的 LLM API 参数与计费](notes/2026-12-02-我摸过的LLM-API参数与计费.md) |

## 目录

- `notes/` —— 每两周一篇的实验笔记
- `labs/` —— 笔记对应的可运行脚本，每个脚本顶部写了「观察点」和跑法
- `labs/results/` —— 脚本跑完存下来的原始响应（脱敏，不含 key）

## 怎么跑 labs

```bash
pip install openai
export DEEPSEEK_API_KEY=sk-xxxx        # Windows: $env:DEEPSEEK_API_KEY="sk-xxxx"
cd labs && python 01_basic.py
```

脚本里的 `_env.py` 会先读环境变量 `DEEPSEEK_API_KEY`，读不到再找 `~/.dsh/.credentials.yaml`。

## 约定

- 每篇笔记固定结构：我做了什么 → 遇到什么问题 → 我怎么判断 → 改了什么 → 结果差异。
- 数字必须来自脚本输出，能对着 `results/*.json` 复核。
- 写"抓不到的坑"优先于写"跑通了什么"。
