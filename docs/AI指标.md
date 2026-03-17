对，这组指标你必须熟。因为你如果以后真要做 AI Infra 负责人，很多判断最后都会落到这几个指标上，而且不是只会背定义，而是要知道：

- 它反映了哪个阶段
- 它背后代表什么工作负载语义
- 它出问题时该怀疑什么
- 它对平台设计意味着什么

我直接给你一版适合 AI Infra 负责人的“推理指标视角表”。  
你可以把它理解成：

**工作负载语义 -> 资源影响 -> 指标变化 -> 平台动作**

---

# 1. 先记住最核心的四个指标

如果只保留最重要的一组，你至少要对这四个特别敏感：

- `TTFT`
- `ITL / TPOT`
- `tokens/s`
- `GPU memory`

它们基本对应四个核心问题：

- `TTFT`：新请求启动快不快
- `ITL / TPOT`：开始回答后流不流畅
- `tokens/s`：整体吞吐高不高
- `GPU memory`：系统还能不能装更多请求

---

# 2. 核心表格

下面这张表你可以先直接记。

| 概念                       | 影响资源                                 | 影响指标                                           | 对平台设计的启示                                                                                                                 |
| -------------------------- | ---------------------------------------- | -------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `prefill`                  | GPU算力、HBM带宽、初始KV cache空间       | `TTFT`、prefill latency、prefill queue time        | prefill 是启动阶段，长 prompt 会直接拉高首字时延；需要关注 prompt 长度分布、prefix cache、admission 和是否做 prefill/decode 分离 |
| `decode`                   | GPU时延、HBM带宽、KV cache读写、跨卡通信 | `ITL / TPOT`、streaming smoothness、decode latency | decode 是持续生成阶段，重点不是单次大算力，而是 token 级低延迟和稳定调度；要关注 active session、continuous batching、token 调度 |
| `KV cache`                 | GPU显存、cache布局、显存碎片、HBM带宽    | `GPU memory`、active session capacity、ITL、OOM率  | KV cache 是推理平台的核心动态成本；决定装箱率、并发上限和长会话承载能力；要做 cache paging、回收、prefix复用、session治理        |
| `context length`           | prefill算力、KV cache占用、HBM容量       | `TTFT`、`GPU memory`、active session capacity      | context 越长，不只是 attention 更重，更会把 cache 和显存放大；要做上下文裁剪、压缩、摘要、RAG chunk 控制                         |
| `batching`                 | GPU算力利用率、显存占用、调度复杂度      | `tokens/s`、`TTFT`、`ITL`                          | batching 提高吞吐，但可能拉高排队和首字时延；需要平衡 throughput 与 latency，不能只追 batch 大                                   |
| `active session`           | KV cache总量、调度压力、显存容量         | `ITL`、`GPU memory`、系统并发上限                  | 活跃会话数高时，decode 路径会被拖重；平台要按 session 做容量规划，而不是只按QPS                                                  |
| `prefix cache`             | GPU算力节省、HBM节省、cache空间          | `TTFT`、prefill cost、tokens/s                     | prefix cache 对长模板、固定 system prompt、Agent 框架特别有价值；网关/ADK 要做输入规范化和模板稳定化                             |
| `continuous batching`      | GPU利用率、调度复杂度、cache组织         | `tokens/s`、`ITL`                                  | decode 场景比静态 batch 更适合 continuous batching；它是吞吐提升关键，但会增加调度复杂度                                         |
| `cache fragmentation`      | 有效显存利用率、分配回收开销             | `GPU memory`、admission success rate、ITL          | 不是总显存够就够，还要防碎片；paged attention、block allocation 很关键                                                           |
| `model size / block depth` | 模型权重显存、计算量、KV cache层数       | `TTFT`、`ITL`、`GPU memory`、tokens/s              | 模型越深越宽，单 token 路径更长、cache 更贵、并行切分更难；不能只看参数总量，要看结构                                            |

---

# 3. 你必须会讲清楚的四个核心映射

这部分最重要，我帮你把你说的那几个指标，一一和工作负载语义映射起来。

---

## 3.1 TTFT 对应什么工作负载语义

`TTFT = Time To First Token`

### 它主要反映什么

它主要反映的是：

**新请求从进入系统到完成 prefill 并吐出首字的总成本。**

### 它背后对应的语义是什么

- prompt 多长
- 上下文有多重
- system prompt 是否很长
- RAG 是否塞了很多 chunk
- Agent 是否有很多工具描述和历史状态

### 你应该怎么理解

TTFT 差，很多时候说明：

- prefill 太重
- prompt 太长
- prefill queue 堵了
- prefix cache 没命中
- admission 不合理

### 平台启示

如果你的业务追求交互感，比如：

- 对话助手
- Copilot
- AI IDE
- 客服机器人

那 TTFT 是最关键的体验指标之一。

---

## 3.2 ITL / TPOT 对应什么工作负载语义

`ITL = Inter-Token Latency`  
`TPOT = Time Per Output Token`

### 它主要反映什么

主要反映：

**模型开始输出之后，每个 token 吐得顺不顺。**

### 它背后对应的语义是什么

- decode 阶段是否顺畅
- active session 多不多
- KV cache 重不重
- token 级调度是否高效
- continuous batching 是否合理

### 你应该怎么理解

如果用户说：

- “首字出来了，但后面卡卡的”
- “像打字机一样一顿一顿”
- “输出越到后面越慢”

那大概率是 decode 路径问题。

### 平台启示

ITL / TPOT 是：

- 长回答场景
- 代码补全
- 实时流式输出
- Agent 持续交互

这些业务的关键体验指标。

---

## 3.3 tokens/s 对应什么工作负载语义

`tokens/s` 通常是吞吐指标。

### 它主要反映什么

系统在单位时间内处理了多少 token。  
既可以看：

- 单实例 tokens/s
- 单集群 tokens/s
- 每卡 tokens/s

### 它背后对应的语义是什么

它更偏：

**系统整体吞吐效率和资源利用率。**

### 你应该怎么理解

tokens/s 高，说明：

- batching 组织得不错
- GPU 利用率可能较高
- runtime 吞吐能力不错

但它不等于用户体验一定好。  
因为可能出现：

- tokens/s 很高
- 但 TTFT 很差
- 用户首字要等很久

所以：

**tokens/s 更像平台侧效率指标，不完全等于前台体验指标。**

### 平台启示

它适合做：

- 成本评估
- 集群容量规划
- runtime 对比
- 调参收益验证

---

## 3.4 GPU memory 对应什么工作负载语义

### 它主要反映什么

显存用了多少，还剩多少，有没有碎片，能不能再装更多 session。

### 它背后对应的语义是什么

它最直接反映的是：

- 模型权重大小
- KV cache 占用
- 上下文长度
- 活跃会话数
- batch 大小
- cache 管理效率

### 你应该怎么理解

推理平台里，显存压力很多时候不是先来自算力，而是来自：

- 长上下文
- 多轮会话
- Agent
- 高并发 session
- cache 累积

所以 GPU memory 是推理平台的核心约束指标之一。

### 平台启示

如果只盯 GPU util，不看显存，很容易误判。  
因为可能：

- GPU util 还行
- 但显存已经没法再接更多 session
- 结果平台扩不起来

---

# 4. 再给你一个“指标 -> 先查哪里”的实战版

这个很适合负责人视角。

## 如果 `TTFT` 高

优先查：

- prompt length 分布
- prefill queue
- prefix cache hit rate
- admission delay
- prefill/decode 是否混部互相抢资源

---

## 如果 `ITL / TPOT` 高

优先查：

- active session 数
- decode queue
- continuous batching 策略
- token 调度效率
- KV cache 命中与布局
- 跨卡通信

---

## 如果 `tokens/s` 低

优先查：

- batching 是否合理
- GPU 利用率
- kernel 效率
- runtime 实现
- request mix 是否太碎
- prefill/decode 是否调度失衡

---

## 如果 `GPU memory` 紧张

优先查：

- KV cache 占用
- context length 分布
- output length 分布
- active session
- cache fragmentation
- 模型副本数
- prefix cache / paging / eviction 策略

---

# 5. 你作为 AI Infra 负责人，至少要盯的指标面板

如果让我给你列一个最小指标面板，我会建议至少包括这些：

## 入口体验

- `TTFT`
- request queue time
- prefill latency
- prefix cache hit rate

## 输出流畅度

- `ITL / TPOT`
- decode latency
- active session count
- stream interruption rate

## 吞吐效率

- `tokens/s`
- GPU util
- SM util
- batch size distribution

## 显存与缓存

- GPU memory used
- KV cache used
- KV cache fragmentation
- cache eviction / reclaim count

## 负载画像

- prompt length distribution
- output length distribution
- session length distribution
- request type distribution（chat / rag / agent / code）

这套面板出来，你对平台的掌控感会完全不一样。

---

# 6. 你可以直接抄到文档里的总结版

下面这段你可以直接用。

**在推理平台中，`TTFT` 主要映射 prefill 阶段的工作负载语义，反映新请求从进入系统到吐出首个 token 的启动成本，因此与 prompt 长度、prefix cache、prefill queue 和 admission 关系最紧密。`ITL/TPOT` 主要映射 decode 阶段的工作负载语义，反映流式生成过程中每个输出 token 的时延，因此与 active session、KV cache、continuous batching 和 token 级调度关系最紧密。`tokens/s` 更偏系统吞吐和资源利用率指标，主要反映 batching、runtime 实现和 GPU 利用效率。`GPU memory` 则直接映射模型权重、KV cache、上下文长度和活跃会话规模，是推理平台容量和装箱能力的核心约束之一。对 AI Infra 负责人来说，真正重要的不是孤立看指标，而是把这些指标和 prefill、decode、KV cache、context length、batching 等工作负载语义一一对应起来。**

---

# 7. 最后给你一句负责人视角的收口

**AI 推理平台的核心，不是只看“算得快不快”，而是要同时看“启动快不快、吐字顺不顺、整体吞吐高不高、显存还能不能继续装”。**

这四件事分别对应：

- `TTFT`
- `ITL / TPOT`
- `tokens/s`
- `GPU memory`

这四个你要盯死。

如果你要，我下一条可以继续帮你补一版更像“汇报材料”的东西：

**《AI 推理平台负责人必须盯住的 20 个核心指标》**  
我可以按“体验、效率、容量、稳定性、成本”五类给你列成完整清单。
