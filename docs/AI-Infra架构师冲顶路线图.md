# AI Infra 架构师冲顶路线图

## 1. 这份文档适合谁

这份路线图面向已经具备深厚基础设施背景、希望系统性切入 AI Infra 的高级工程师或架构师。尤其适合以下画像：

- 已经长期做 `PaaS / 中间件 / 容器平台`
- 熟悉 `Kubernetes / CNI / Service Mesh / eBPF / 虚拟网络`
- 做过 `GPU 调度 / 多租户隔离 / 资源治理 / 平台工程`
- 能驾驭复杂分布式系统，但不以算法和 CUDA Kernel 开发为主战场

你的现状不是“从零入门 AI”，而是“把已有 infra 能力升级为 AI 工作负载感知的 infra 能力”。核心任务不是补齐算法研究，而是建立以下映射：

`模型语义 -> 运行时行为 -> 资源画像 -> 调度策略 -> 平台产品化`

## 2. 最终要成为怎样的 AI Infra 架构师

冲顶后的目标，不是单点会某个框架，而是具备完整的 AI 基础设施判断力：

- 能看懂 `训练` 和 `推理` 的系统瓶颈本质
- 能根据 `Transformer / MoE / 长上下文 / 多 LoRA / 多模型` 的负载差异设计平台
- 能把 `GPU / 网络 / 存储 / 编排 / runtime / gateway / observability` 串成闭环
- 能站在 `集群级`、`平台级`、`多云异构级` 做架构取舍
- 能判断什么时候用 `外部大模型`，什么时候用 `自建推理`，什么时候做 `混合路由`
- 能主导一套企业级 AI Platform 的资源、流量、治理、成本、SLO 设计

你需要形成的不是某个点状技能，而是下面这张能力图谱。

## 3. AI Infra 全景能力图谱

### 3.1 第一层：模型工作负载语义

这是你必须补齐的第一层，因为 AI Infra 的很多问题其实不是“机器不够”，而是“工作负载特征没理解”。

配套文档：

- [模型工作负载语义](./模型工作负载语义.md)
- [第一层模型工作负载语义学习清单](./第一层模型工作负载语义学习清单.md)

必须吃透：

- `Transformer` 基本结构
- `prefill` 与 `decode` 的资源差异
- `KV Cache` 的生命周期、容量与复用
- `MoE` 的 expert 路由、负载不均衡与并行方式
- `context length` 对显存、延迟和吞吐的影响
- `LoRA / PEFT` 对服务编排、模型装载和缓存的影响
- `quantization` 对精度、带宽、显存和吞吐的影响
- `checkpoint / activation checkpointing` 对训练资源的影响

达到的标准：

- 能解释为什么同样是 70B，`dense` 模型和 `MoE` 模型的资源画像不同
- 能解释为什么推理系统必须区分 `TTFT`、`TPOT`、`吞吐`
- 能解释为什么长上下文、Agent、多轮会话会把问题推向 `KV Cache` 和 `内存层级`

### 3.2 第二层：加速器与单机节点架构

你不必成为 CUDA 算法工程师，但必须建立能指导架构决策的硬件认知。

必须掌握：

- `CUDA` 执行模型：thread / block / warp / stream / kernel launch
- 内存层级：`register / shared memory / HBM / pinned memory`
- `PCIe / NVLink / NVSwitch` 的差异
- `NUMA / CPU pinning / IRQ / IOMMU`
- `MIG`、`time-slicing`、`MPS` 的适用边界
- `DMA`、`GPUDirect RDMA`、`GPUDirect Storage`
- 容器内 GPU 暴露方式：`Device Plugin -> CDI -> DRA`

达到的标准：

- 能判断瓶颈在 `算力`、`带宽`、`同步`、`显存` 还是 `host-device copy`
- 能看懂单机多卡为什么有时 `TP` 好，有时 `PP` 更稳
- 能把 GPU 节点设计与 K8s 编排策略联动起来

### 3.3 第三层：分布式训练运行时

这一层决定你是否能真正理解训练平台。

配套文档：

- [分布式训练运行时学习清单](./分布式训练运行时学习清单.md)

必须掌握：

- `PyTorch Distributed`
- `DDP`
- `FSDP`
- `Megatron Core`
- 并行策略：`DP / TP / PP / CP / EP`
- `NCCL` 通信与拓扑
- checkpoint、shard、断点恢复、重分片
- 训练任务的失败域和弹性边界

达到的标准：

- 能判断什么时候用 `FSDP`，什么时候上 `TP + PP`
- 能分析训练慢是慢在 `all-reduce`、`all-gather`、`pipeline bubble` 还是存储
- 能给出 8 卡、32 卡、128 卡训练平台的架构演进路线

### 3.4 第四层：推理运行时与服务数据面

这层是企业最容易出业务价值、也是最容易做平台化的地方。

必须掌握：

- `vLLM`
- `Triton Inference Server`
- `KServe`
- `Ray Serve LLM`
- continuous batching
- paged attention
- `prefill-decode disaggregation`
- `multi-LoRA`
- OpenAI compatible serving
- 多模型装箱、模型热加载、冷启动与预热

达到的标准：

- 能做出吞吐优先、低延迟优先、成本优先三种推理架构
- 能解释 `vLLM`、`Triton`、`Ray Serve LLM` 的使用边界
- 能从平台视角设计统一推理入口和多模型管理

### 3.5 第五层：Kubernetes 原生 AI 编排

这层是你最可能形成明显差异化优势的地方。

必须掌握：

- `LeaderWorkerSet (LWS)`
- `Volcano`
- `Kueue`
- `gang scheduling`
- `topology aware scheduling`
- `Dynamic Resource Allocation (DRA)`
- `Container Device Interface (CDI)`
- admission、quota、queue、cohort、preemption
- batch workload 与 long-running serving workload 的统一编排思路

达到的标准：

- 不再只从 `Pod -> Node` 看调度，而是从 `Workload -> Admission -> Claim -> Placement -> Runtime`
- 能设计 AI 作业和 AI 推理实例的统一资源模型
- 能把资源管理从“设备枚举”升级成“工作负载感知”

### 3.6 第六层：AI 集群数据面

这层决定你的平台能否真正把训练和推理跑稳。

必须掌握：

- `RDMA / RoCE / IB`
- `GPUDirect RDMA`
- `GPUDirect Storage`
- 对象存储、并行文件系统、local cache
- checkpoint pipeline
- 模型权重分发
- 镜像和权重预热
- 大模型文件生命周期和版本治理

达到的标准：

- 能判断 AI 集群是卡在网、卡在盘、卡在 checkpoint 还是卡在权重分发
- 能设计面向训练与推理的分层缓存体系
- 能把数据面性能与任务生命周期整合考虑

```mermaid
flowchart LR
    A["网络
RDMA / RoCE / IB
GPU <-> GPU
NIC <-> GPU"] --> B["存储
对象存储 / 并行文件系统 / 本地NVMe
数据集 / 权重 / checkpoint"]
    B --> C["Checkpoint
local staging
async flush
remote durable store"]
    C --> D["权重分发
镜像分发 / 模型分发 / 权重预热"]
    D --> E["缓存
本地NVMe / Page Cache / Prefix Cache / KV Cache / 热权重"]
    E --> F["生命周期
训练step循环
推理副本冷启动 -> 热副本 -> 扩缩容"]

    G["训练关注点
持续供数 / 通信效率 / checkpoint开销"] -.-> A
    G -.-> B
    G -.-> C
    G -.-> E

    H["推理关注点
冷启动 / TTFT / 热副本 / 请求复用"] -.-> A
    H -.-> B
    H -.-> D
    H -.-> E
    H -.-> F

```

### 3.7 第七层：编译器、中间层与异构抽象

这一层很多 infra 人会回避，但你如果想冲顶，不能绕开。

必须掌握：

- `torch.compile`
- `TorchInductor`
- `Triton` 作为 codegen 层的角色
- `StableHLO`
- `XLA`
- `PJRT`
- vendor backend 的接入方式

目标不是写编译器，而是要建立以下认知：

- 前端框架如何落到 IR
- IR 如何落到运行时和 codegen
- 为什么不同硬件适配成本差异巨大
- 为什么 TPU / ROCm / Gaudi / Neuron 的生态成熟度不同

### 3.8 第八层：平台产品化与多云异构治理

这是 AI Infra 架构师真正拉开差距的最终层。

必须掌握：

- `NVIDIA / AMD ROCm / TPU / Gaudi / Inferentia`
- 自建模型与外部模型统一接入
- `AI Gateway`
- 流量路由、熔断、限流、fallback
- 用量计费、成本归集、配额
- 审计、安全、策略控制
- `SLO / SLA`
- 组织级平台建设方法

达到的标准：

- 能设计企业级统一 AI 平台
- 能同时支撑外部模型 API 和内部 GPU 集群
- 能把“技术平台”收口成“业务可用能力”

## 4. 你的背景优势与短板定位

### 4.1 你已经具备的优势

- `Kubernetes` 编排基础强
- 对 `GPU 调度 / 多租户隔离 / 云厂商硬件适配` 已有积累
- 熟悉 `容器、网络、eBPF、PaaS 中间件`
- 天然适合做 `AI workload orchestrator`、`AI runtime platform`、`AI gateway`

### 4.2 你最需要补齐的短板

- 模型语义理解还不够系统
- 对训练 runtime 的经验需要从“知道概念”升级到“能做取舍”
- 对推理 runtime 的内部机制需要补足
- 对 `CUDA / XLA / Triton / PJRT` 的理解需要建立工程视角
- 对 `训练 / 推理 / 外部 provider` 三位一体的平台抽象需要进一步收口

### 4.3 你的最佳切入顺序

不要从算法课开始，也不要从手写 CUDA kernel 开始。最佳顺序应该是：

1. 模型工作负载语义
2. 推理 runtime 与 serving
3. 训练 runtime 与并行策略
4. K8s 原生 AI 编排升级
5. 集群数据面与性能工程
6. 编译器与异构硬件抽象
7. 平台产品化与多云治理

## 5. 十二个月进阶路线

## 5.1 第 1 阶段：补足 AI 工作负载语义基础（第 1-6 周）

目标：形成“模型语义到资源画像”的直觉。

建议先配合以下文档一起推进：

- [模型工作负载语义](./模型工作负载语义.md)
- [第一层模型工作负载语义学习清单](./第一层模型工作负载语义学习清单.md)

重点学习：

- Transformer、Attention、KV Cache
- `prefill / decode`
- `dense` 与 `MoE`
- `LoRA / PEFT`
- `quantization`
- 长上下文对推理系统的影响

阶段产出：

- 写一篇自己的总结，题目可以是《LLM 工作负载如何映射到资源与平台设计》
- 能解释以下问题：
  - 为什么推理瓶颈经常不是纯算力问题
  - 为什么长上下文会先把系统拖到显存和 cache 管理问题
  - 为什么 Agent 流量对推理平台和网关要求更高

## 5.2 第 2 阶段：建立单机 GPU 节点认知（第 7-10 周）

目标：能从硬件和 runtime 角度分析单机问题。

重点学习：

- CUDA 执行模型
- HBM、PCIe、NVLink、NVSwitch
- `MIG / time-slicing / MPS`
- NUMA、CPU pinning、host-device 数据路径
- DCGM 指标体系

阶段产出：

- 能独立分析一次 GPU OOM
- 能区分“显存不足”和“显存碎片 / allocator 行为问题”
- 能基于单机多卡拓扑给出推理部署建议

## 5.3 第 3 阶段：打通训练运行时（第 3-4 个月）

目标：真正进入训练 infra 领域。

重点学习：

- `torch.distributed`
- `FSDP`
- `Megatron Core`
- `DP / TP / PP / CP / EP`
- `NCCL`
- checkpoint 和恢复

阶段产出：

- 完成一次多机多卡训练实验
- 画出 8 卡、32 卡、128 卡的并行策略选型图
- 总结《训练平台中的通信、显存与恢复设计》

## 5.4 第 4 阶段：打通推理运行时（第 5-6 个月）

目标：具备平台化推理系统设计能力。

重点学习：

- `vLLM`
- `Triton`
- `KServe`
- `Ray Serve LLM`
- continuous batching
- paged attention
- `PD disaggregation`
- OpenAI API 兼容层

阶段产出：

- 做一个统一推理平台 MVP
- 至少比较 3 种形态：
  - `vLLM` 原生部署
  - `KServe + vLLM`
  - `Ray Serve LLM`
- 对比维度：
  - `TTFT`
  - `TPOT`
  - 吞吐
  - 运维复杂度
  - 扩缩容模型

## 5.5 第 5 阶段：升级 K8s AI 编排能力（第 7-8 个月）

目标：从“GPU 调度”升级为“AI workload orchestration”。

重点学习：

- `Kueue`
- `LWS`
- `Volcano`
- `DRA`
- `CDI`
- topology aware scheduling
- queue、quota、cohort、admission

阶段产出：

- 设计一套 AI workload admission 架构
- 区分 training job、batch inference、online inference 的调度模型
- 形成自己的观点：
  - Device Plugin 时代的问题是什么
  - `DRA + CDI + workload-aware scheduling` 为什么是未来方向

## 5.6 第 6 阶段：打通 AI 集群数据面（第 9-10 个月）

目标：补齐训练与推理稳定性的底座。

重点学习：

- `RDMA / RoCE / IB`
- `GPUDirect RDMA`
- `GPUDirect Storage`
- checkpoint pipeline
- 对象存储和本地 cache 联动
- 模型权重分发与镜像预热

阶段产出：

- 画出训练集群的数据面架构图
- 画出推理平台的模型分发与缓存分层图
- 输出《AI 集群为什么慢》问题树

## 5.7 第 7 阶段：补齐编译器与异构抽象（第 11 个月）

目标：建立对异构加速生态的上层判断力。

重点学习：

- `torch.compile`
- `TorchInductor`
- `Triton`
- `StableHLO`
- `XLA`
- `PJRT`

阶段产出：

- 能解释 PyTorch 路线和 XLA 路线的差异
- 能解释为什么某些硬件更容易适配某些框架
- 能输出《AI Infra 中编译器层到底重要在哪里》

## 5.8 第 8 阶段：平台产品化收口（第 12 个月）

目标：完成从“系统专家”到“平台架构师”的跃迁。

重点学习：

- 自建推理与外部 provider 混合路由
- `AI Gateway`
- 成本、配额、审计、SLO
- 多云异构硬件抽象
- 面向组织的 AI 平台能力分层

阶段产出：

- 给出一份企业级 AI 平台蓝图
- 覆盖训练、推理、gateway、外部模型接入、观测、治理、计费
- 形成你自己的平台分层方法论

## 6. 冲顶路线图

下面这张图是适合你这类背景的“AI Infra 架构师冲顶主线”。

```mermaid
flowchart TD
    A["现有基础<br/>PaaS / K8s / GPU调度 / 网络 / eBPF"] --> B["阶段1<br/>LLM工作负载语义"]
    B --> C["阶段2<br/>单机GPU与节点架构"]
    C --> D["阶段3<br/>训练运行时<br/>PyTorch Distributed / FSDP / Megatron / NCCL"]
    C --> E["阶段4<br/>推理运行时<br/>vLLM / Triton / KServe / Ray Serve LLM"]
    D --> F["阶段5<br/>K8s原生AI编排<br/>Kueue / LWS / Volcano / DRA / CDI"]
    E --> F
    F --> G["阶段6<br/>AI集群数据面<br/>RDMA / GDS / 权重分发 / Checkpoint"]
    G --> H["阶段7<br/>编译器与异构抽象<br/>torch.compile / Triton / XLA / PJRT"]
    H --> I["阶段8<br/>平台产品化与多云治理<br/>AI Gateway / 成本 / 配额 / 审计 / SLO"]
    I --> J["目标形态<br/>企业级AI Infra总架构师"]
```

## 7. 四条必须打穿的主线

### 7.1 主线 A：训练系统

学习路径：

- `PyTorch Distributed`
- `FSDP`
- `Megatron Core`
- `NCCL`
- checkpoint / restart / shard

最后要达到的能力：

- 你能看懂一个训练平台的真实瓶颈
- 你能给出不同规模训练作业的并行策略
- 你能把训练系统和编排系统联动起来

### 7.2 主线 B：推理系统

学习路径：

- `vLLM`
- `Triton`
- `KServe`
- `Ray Serve LLM`
- batching、cache、routing、autoscaling

最后要达到的能力：

- 你能做企业级推理平台
- 你能围绕 `TTFT / TPOT / 吞吐 / 成本` 做系统优化
- 你能把推理 runtime 和网关治理接起来

### 7.3 主线 C：K8s 原生 AI 编排

学习路径：

- `Volcano`
- `Kueue`
- `LWS`
- `DRA`
- `CDI`
- topology aware scheduling

最后要达到的能力：

- 你能定义面向 AI 负载的资源模型
- 你能统一在线与离线 AI 工作负载的编排策略
- 你能从 Pod 视角提升到 workload 视角

### 7.4 主线 D：异构硬件与平台治理

学习路径：

- `ROCm`
- `TPU`
- `Gaudi`
- `Inferentia`
- 自建与外部模型混合平台

最后要达到的能力：

- 你能做多云异构平台抽象
- 你不会被单一厂商生态锁死
- 你具备组织级 AI 平台建设能力

## 8. 每个阶段到底该看什么

以下材料优先看官方和一手资料，避免被二手解读带偏。

### 8.1 Kubernetes 与 AI 编排

- Kubernetes DRA 概念文档：
  - <https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/>
- Kubernetes DRA 工作负载使用方式：
  - <https://kubernetes.io/docs/tasks/configure-pod-container/assign-resources/allocate-devices-dra/>
- Kueue Concepts：
  - <https://kueue.sigs.k8s.io/docs/concepts/>
- Kueue 管理 LeaderWorkerSet：
  - <https://kueue.sigs.k8s.io/docs/tasks/run/leaderworkerset/>
- Volcano PodGroup / Gang Scheduling：
  - <https://volcano.sh/en/docs/podgroup/>

### 8.2 GPU、节点与可观测性

- CUDA C++ Programming Guide：
  - <https://docs.nvidia.com/cuda/pdf/CUDA_C_Programming_Guide.pdf>
- NVIDIA GPU Operator CDI：
  - <https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/cdi.html>
- NVIDIA GPU Operator GPU Sharing / Time-Slicing：
  - <https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html>
- NVIDIA GPU Operator MIG：
  - <https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html>
- NVIDIA GPU Operator RDMA：
  - <https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html>
- NVIDIA DCGM：
  - <https://docs.nvidia.com/datacenter/dcgm/latest/user-guide/feature-overview.html>

### 8.3 训练运行时

- PyTorch Distributed：
  - <https://docs.pytorch.org/docs/stable/distributed.html>
- PyTorch FSDP：
  - <https://docs.pytorch.org/docs/stable/fsdp.html>
- PyTorch FSDP Tutorial：
  - <https://docs.pytorch.org/tutorials/intermediate/FSDP1_tutorial.html>
- Megatron Core Parallelism Guide：
  - <https://docs.nvidia.com/megatron-core/developer-guide/0.15.0/user-guide/parallelism-guide.html>
- NCCL User Guide：
  - <https://docs.nvidia.com/deeplearning/nccl/user-guide/docs/index.html>

### 8.4 推理运行时

- vLLM Distributed Serving：
  - <https://docs.vllm.ai/en/latest/serving/distributed_serving.html>
- Ray Serve LLM：
  - <https://docs.ray.io/en/latest/serve/llm>
- KServe：
  - <https://kserve.github.io/website/>
- Triton Inference Server：
  - <https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/>

### 8.5 编译器与异构抽象

- OpenXLA XLA:GPU Architecture：
  - <https://openxla.org/xla/gpu_architecture>
- OpenXLA PJRT：
  - <https://openxla.org/xla/pjrt>
- Torch Compile End-to-End Tutorial：
  - <https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial.html>

### 8.6 平台与网关

- Envoy AI Gateway：
  - <https://aigateway.envoyproxy.io/docs>
- Envoy AI Gateway Metrics：
  - <https://aigateway.envoyproxy.io/docs/capabilities/metrics/>
- Envoy AI Gateway Security：
  - <https://aigateway.envoyproxy.io/docs/capabilities/security/>

### 8.7 异构硬件

- AMD ROCm：
  - <https://rocm.docs.amd.com/en/latest/>
- Google Cloud TPU on GKE：
  - <https://cloud.google.com/kubernetes-engine/docs/concepts/tpus>
- Intel Gaudi on Kubernetes：
  - <https://docs.habana.ai/en/latest/Installation_Guide/Additional_Installation/Kubernetes_Installation/Kubernetes_Operator.html>
- AWS Inferentia on EKS：
  - <https://docs.aws.amazon.com/eks/latest/userguide/inferentia-support.html>

## 9. 三个必须亲手做的旗舰项目

### 9.1 项目一：K8s 原生多节点推理平台

目标：

- 用 `vLLM` 作为核心推理引擎
- 用 `KServe` 或 `Ray Serve LLM` 做服务编排层
- 用 `Kueue / LWS / Volcano` 做 AI workload 编排
- 提供 OpenAI compatible API

必须做出来的能力：

- 模型部署
- 版本管理
- 多租户隔离
- 扩缩容
- 观测
- 灰度
- 成本统计

### 9.2 项目二：分布式训练平台 MVP

目标：

- 跑通 `PyTorch Distributed + FSDP`
- 对接 `Megatron Core`
- 加上调度准入、checkpoint 管理、失败恢复

必须做出来的能力：

- 训练作业提交
- 并行策略配置
- 资源拓扑感知
- 训练指标采集
- checkpoint 生命周期管理

### 9.3 项目三：统一 AI Gateway 与混合模型平台

目标：

- 统一接入外部大模型 provider 和自建推理服务
- 支持路由、fallback、限流、配额、审计、成本观测

必须做出来的能力：

- API 统一化
- provider 路由
- token 成本归集
- 模型级和租户级配额控制
- 流量治理与安全策略

## 10. 你应该刻意跳过什么

如果目标是 AI Infra 架构师，而不是算法研究员，下面这些内容不要过早深挖：

- 不要一开始就钻 `Transformer` 数学推导细节
- 不要先花大量时间手写高性能 CUDA kernel
- 不要沉迷各种论文排行榜和模型新花样
- 不要把大部分时间放在 prompt engineering
- 不要把 AI Infra 理解成“只做 GPU 调度”

你要关注的是：

- 工作负载语义
- 运行时
- 编排
- 数据面
- 可观测性
- 多云异构
- 平台治理

## 11. 每周建议节奏

如果你要持续一年推进，建议采用下面的节奏：

- 每周看 2 篇官方文档或一手资料
- 每周做 1 次实验或复盘
- 每两周写 1 篇技术笔记
- 每月形成 1 个结构化输出：
  - 方案图
  - 选型对比
  - 问题树
  - 项目设计说明

推荐你的输出物类型：

- 《某类 AI 负载的资源画像》
- 《训练平台并行策略选型图》
- 《推理平台性能指标体系》
- 《AI Gateway 架构设计》
- 《多云异构 GPU 平台能力模型》

## 12. 判断自己是否冲顶成功的标准

当你达到下面这些状态，说明你已经非常接近“AI Infra 架构师冲顶”：

- 你能把训练、推理、外部模型接入放进同一平台视图
- 你能把 GPU、网络、存储、runtime、编排、gateway 统一建模
- 你能基于工作负载语义做资源和平台设计
- 你能解释多个技术路线的适用边界，而不是只会推某一个方案
- 你能从“某个组件负责人”升级成“平台总架构负责人”

## 13. 最后的路线判断

对你这种背景的人来说，AI Infra 最值得冲的方向，不是再做一遍通用云原生平台，而是做下面这个交叉带：

`AI Workload Semantics + GPU/Network/Data Plane + K8s Orchestration + Runtime Platform + AI Gateway + Multi-Cloud Governance`

这条线的壁垒高、系统性强，而且与你原有能力重叠度最大。

如果继续沿这条路线推进，你最有机会形成的定位不是“懂一点 AI 的 infra 人”，而是：

`能主导企业级训练/推理/混合模型平台的一线 AI Infra 总架构师`
