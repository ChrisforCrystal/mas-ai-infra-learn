```mermaid
flowchart LR
    A["请求进入<br/>OpenAI-compatible API"] --> B["鉴权 / 配额 / 路由 / 选模型"]
    B --> C["选择 base model / adapter<br/>检查 prefix cache"]
    C --> D["Prefill<br/>处理 prompt，建立初始 KV cache"]
    D --> E["KV cache 分块存储<br/>PagedAttention block table 建立"]
    E --> F["进入 continuous batching<br/>与其他活跃请求一起调度"]
    F --> G["Decode loop<br/>每轮生成 1 个 token"]
    G --> H["Streaming 返回 token"]
    H --> I{"请求结束？"}
    I -- "否" --> F
    I -- "是" --> J["释放 KV cache / 记录计量 / 审计日志"]

```
