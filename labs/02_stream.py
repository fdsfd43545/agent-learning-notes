"""02 流式调用：观察 token 逐个到达。

做法：遍历 chunk，每个 chunk 记一个时间戳，最后画一条"第几个 token 在几毫秒到达"的时间线。
对比对象：01 的非流式——非流式必须等全部生成完才有第一个字节。

跑法：python 02_stream.py
"""
import time

from _env import MODEL, get_client, usage_dict, save_json

PROMPT = "用三句话介绍杭州，每句不超过 20 字。"

client = get_client()
t0 = time.perf_counter()

stream = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": PROMPT}],
    stream=True,
)

arrivals = []      # (毫秒, 文本片段)
pieces = []
reasoning = []
t_first = None
usage = {}

for chunk in stream:
    if chunk.usage:                      # 流式下 usage 通常在最后一个 chunk
        usage = usage_dict(chunk.usage)
    if not chunk.choices:
        continue
    delta = chunk.choices[0].delta
    rc = getattr(delta, "reasoning_content", None)
    if rc:
        reasoning.append(rc)
    if delta.content:
        now = (time.perf_counter() - t0) * 1000
        if t_first is None:
            t_first = now
        arrivals.append((round(now, 1), delta.content))
        pieces.append(delta.content)

t_total = (time.perf_counter() - t0) * 1000
text = "".join(pieces)

print("=== 拼起来的回复 ===")
print(text)
print()
print(f"chunk 数（有文本的）: {len(arrivals)}")
print(f"首字到达: {t_first:.0f} ms")
print(f"全部结束: {t_total:.0f} ms")
print()
print("=== 前 12 个 token 的到达时间 ===")
for ms, piece in arrivals[:12]:
    print(f"{ms:8.1f} ms  {piece!r}")
print("...")
print("=== 最后 3 个 ===")
for ms, piece in arrivals[-3:]:
    print(f"{ms:8.1f} ms  {piece!r}")

# 间隔分布：看"每来一个字要等多久"
gaps = [round(arrivals[i + 1][0] - arrivals[i][0], 1) for i in range(len(arrivals) - 1)]
if gaps:
    print()
    print(f"相邻 token 间隔: 最小 {min(gaps):.0f} ms / 中位 {sorted(gaps)[len(gaps)//2]:.0f} ms / 最大 {max(gaps):.0f} ms")

if reasoning:
    print()
    print("=== 模型先输出的思考内容（reasoning_content）===")
    print("".join(reasoning)[:600])

print()
print("usage:", usage)

save_json("02_stream.json", {
    "prompt": PROMPT,
    "content": text,
    "reasoning_preview": "".join(reasoning)[:2000],
    "chunk_count": len(arrivals),
    "ttft_ms": round(t_first, 1) if t_first else None,
    "total_ms": round(t_total, 1),
    "arrivals": arrivals,
    "gaps_ms": gaps,
    "usage": usage,
})
print("已保存 results/02_stream.json")
