"""03b top_p 补充实验：单次对比说服力不够，改用「多样本看多样性」。

为什么补这一步：
  03 里 flash 的 top_p=0.1 与 top_p=1.0 各只跑一次，输出不同。
  但不同可能只是 temperature（此时是默认 1.0）在随机，不能证明 top_p 起了作用。
  所以固定 temperature=0.8，每个 top_p 跑 3 次，数「3 次里有几种不同答案」：
    - top_p 真的生效（概率质量被截断到 1%）→ 每次都挑最可能的词 → 3 次几乎一样；
    - top_p 被忽略 → 3 次应该像没设一样散开。
  三个样本还不足以下定论，但方向比单次对比清楚得多。

跑法：python 03b_top_p.py
"""
from collections import Counter
from datetime import datetime, timezone

from _env import MODEL, MODEL_PRO, cost_usd, get_client, usage_dict, save_json

client = get_client()
NOW = datetime.now(timezone.utc)
PROMPT = "写一句 15 字以内的广告语，卖一把旧木椅。只输出广告语本身。"


def call(model, top_p):
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.8,
        top_p=top_p,
        max_tokens=150,
        extra_body={"thinking": {"type": "disabled"}},
    )
    u = usage_dict(resp.usage)
    return resp.choices[0].message.content.strip(), u, cost_usd(model, u, NOW)


rows = []
total = 0.0
for model in (MODEL, MODEL_PRO):
    for tp in (0.01, 0.99):
        outs = []
        for rep in range(3):
            text, u, c = call(model, tp)
            total += c["usd_total"]
            outs.append(text)
        distinct = len(Counter(outs))
        rows.append({"model": model, "top_p": tp, "outputs": outs, "distinct": distinct})
        print(f"\n===== {model} / top_p={tp} : 3 次里 {distinct} 种不同 =====")
        for i, t in enumerate(outs, 1):
            print(f"  [{i}] {t}")

print("\n########## 结论 ##########")
for r in rows:
    print(f"{r['model']:<16} top_p={r['top_p']:<5} 不同答案数 = {r['distinct']}/3")

save_json("03b_top_p.json", {"prompt": PROMPT, "temperature": 0.8, "rows": rows,
                             "total_usd": round(total, 8), "at": NOW.isoformat()})
print(f"\n合计 ${total:.6f}，已保存 results/03b_top_p.json")
