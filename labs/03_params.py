"""03 参数对比：temperature / top_p / max_tokens。

关键前提（来自官方文档，第 02 步已经亲眼看到思考过程）：
  默认是「思考模式」，而思考模式下 temperature 完全无效、top_p 只认 0.95~1.0。
  所以对比 temperature 时必须先关掉思考：extra_body={"thinking": {"type": "disabled"}}。
  不关的话你会得出"改 temperature 没影响"的错误结论——错的不是接口，是模式。

实验设计：
  A. temperature=0 ×2  vs  temperature=1.5 ×2     同一 prompt，看两次之间是否一致
  B. top_p=0.1 vs 1.0，在 deepseek-flash 非思考模式（文档说此时被固定为 1.0）
     再在 deepseek-v4-pro 非思考模式跑一次（文档说此时 top_p 生效）
  C. max_tokens=20 vs 300，看是否被截断（finish_reason 会变成 length）

跑法：python 03_params.py
"""
from datetime import datetime, timezone

from _env import MODEL, MODEL_PRO, cost_usd, get_client, usage_dict, save_json

client = get_client()
NOW = datetime.now(timezone.utc)
NON_THINKING = {"thinking": {"type": "disabled"}}


def chat(prompt, model=MODEL, thinking=False, **kw):
    """发一次请求，返回 (文本, finish_reason, usage, 费用明细)。"""
    args = dict(model=model, messages=[{"role": "user", "content": prompt}], **kw)
    if not thinking:
        args["extra_body"] = NON_THINKING
    resp = client.chat.completions.create(**args)
    u = usage_dict(resp.usage)
    return resp.choices[0].message.content, resp.choices[0].finish_reason, u, cost_usd(model, u, NOW)


PROMPT = "给一家只卖手冲咖啡的小店起 5 个名字，一行一个，不要解释。"

runs = []


def record(label, text, finish, usage, cost, **params):
    runs.append({
        "label": label, "params": params, "text": text,
        "finish_reason": finish, "usage": usage, "cost": cost,
    })
    print(f"\n----- {label} -----")
    print(f"参数: {params or '(默认)'}")
    print(f"finish_reason: {finish}   tokens: in={usage.get('prompt_tokens')} out={usage.get('completion_tokens')} "
          f"reasoning={(usage.get('completion_tokens_details') or {}).get('reasoning_tokens')}")
    print(text)


# ---------- A. temperature ----------
print("\n########## A. temperature ##########")
for temp in (0.0, 1.5):
    for i in (1, 2):
        text, fin, u, c = chat(PROMPT, temperature=temp, max_tokens=200)
        record(f"A / temperature={temp} / 第{i}次", text, fin, u, c, temperature=temp)

# ---------- B. top_p ----------
print("\n########## B. top_p ##########")
for model in (MODEL, MODEL_PRO):
    for tp in (0.1, 1.0):
        text, fin, u, c = chat(PROMPT, model=model, top_p=tp, max_tokens=200)
        record(f"B / {model} / top_p={tp}", text, fin, u, c, model=model, top_p=tp)

# ---------- C. max_tokens ----------
print("\n########## C. max_tokens ##########")
LONG_PROMPT = "用 200 字介绍西湖的历史。"
for mt in (20, 300):
    text, fin, u, c = chat(LONG_PROMPT, max_tokens=mt)
    record(f"C / max_tokens={mt}", text, fin, u, c, max_tokens=mt)

# ---------- 汇总 ----------
print("\n########## 汇总 ##########")
same_temp0 = runs[0]["text"] == runs[1]["text"]
same_temp15 = runs[2]["text"] == runs[3]["text"]
print(f"temperature=0   两次输出完全相同: {same_temp0}")
print(f"temperature=1.5 两次输出完全相同: {same_temp15}")
for r in runs:
    if r["label"].startswith("B /"):
        print(f"{r['label']}: {r['text'].replace(chr(10), ' | ')[:80]}")
total = sum(r["cost"]["usd_total"] for r in runs)
print(f"\n本次共 {len(runs)} 次请求，合计 ${total:.6f}")

save_json("03_params.json", {
    "note": "thinking 默认开启，temperature 在思考模式下无效；本实验已显式关闭思考",
    "runs": runs,
    "comparison": {
        "temperature_0_identical": same_temp0,
        "temperature_1_5_identical": same_temp15,
    },
    "total_usd": round(total, 8),
    "at": NOW.isoformat(),
})
print("已保存 results/03_params.json")
