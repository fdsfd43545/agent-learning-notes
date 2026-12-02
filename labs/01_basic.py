"""01 最小非流式调用：一次请求，一次性拿到完整回复。

观察点：
1. 请求体只有 model + messages 就能跑；
2. 响应的 choices[0].message.content 是答案；
3. 响应里还有个 usage，后面单独看。

跑法：python 01_basic.py
"""
from _env import MODEL, get_client, usage_dict, save_json

client = get_client()

resp = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "你是一个简洁的中文助手，回答控制在两句话内。"},
        {"role": "user", "content": "用一句话解释什么是 LLM API。"},
    ],
)

msg = resp.choices[0].message
print("=== 回复 ===")
print(msg.content)
print()
print("=== 元信息 ===")
print("id            :", resp.id)
print("model         :", resp.model)
print("finish_reason :", resp.choices[0].finish_reason)
print("usage         :", usage_dict(resp.usage))

save_json("01_basic.json", {
    "request": {"model": MODEL, "messages": [
        {"role": "system", "content": "你是一个简洁的中文助手，回答控制在两句话内。"},
        {"role": "user", "content": "用一句话解释什么是 LLM API。"},
    ]},
    "response": {
        "id": resp.id,
        "model": resp.model,
        "finish_reason": resp.choices[0].finish_reason,
        "content": msg.content,
        "usage": usage_dict(resp.usage),
    },
})
print("\n已保存 results/01_basic.json")
