# 单机 GPU 节点认知学习清单

## 1. 这份清单怎么用

这份清单对应路线图里的 `5.2 第 2 阶段：建立单机 GPU 节点认知（第 7-10 周）`。目标不是把 CUDA、硬件和 runtime 全部学成底层专家，而是在 `4 周` 内建立足够支撑 AI Infra 判断的单机节点直觉。

这一阶段的核心问题不是“会不会调 API”，而是：

- 这张 GPU 卡到底在忙什么
- 为什么同样是 GPU OOM，成因可能完全不同
- 为什么同样是单机 8 卡，部署建议会因为拓扑不同而不同
- 为什么 runtime 行为会让问题看起来像算力问题，其实是显存、带宽或 host-device 路径问题

建议节奏：

- 每周只围绕一个主题，不并行发散
- 每天必须有输出，哪怕只有一张问题树或一段 200 字说明
- 读资料时只问一个问题：
  - `这个知识点会如何改变我对单机 GPU 资源、瓶颈和部署建议的判断`

配套阅读：

- [AI-Infra架构师冲顶路线图](./AI-Infra架构师冲顶路线图.md)
- [模型工作负载语义](./模型工作负载语义.md)
- [第一层模型工作负载语义学习清单](./第一层模型工作负载语义学习清单.md)

## 2. 四周执行计划

## 第 1 周：建立 CUDA 与 GPU 执行直觉

### Day 1：CUDA 执行模型总览

看什么：

- [CUDA C++ Programming Guide: Programming Model](https://docs.nvidia.com/cuda/cuda-c-programming-guide/index.html#programming-model)
- [CUDA C++ Best Practices Guide](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/)

看完要会什么：

- 理解 host 和 device 的基本分工
- 理解 grid / block / thread 的基本层级
- 理解 kernel launch 只是开始，不等于 GPU 一定高效执行

当天输出：

- 写一段说明：
  - `为什么 GPU 不是“更快的 CPU”，而是另一种执行模型`

自检问题：

- 为什么一个 kernel 能跑起来，不代表这张卡的利用率就一定高

先看 1.2 Programming Model
再补 1.1 Introduction
再看 1.3 The CUDA platform
然后跳到 2.1 Intro to CUDA C++
最后扫 2.2 Writing CUDA SIMT Kernels

### Day 2：SM、warp 与 occupancy

看什么：

- [CUDA C++ Programming Guide: Hardware Implementation](https://docs.nvidia.com/cuda/cuda-c-programming-guide/index.html#hardware-implementation)
- [CUDA Occupancy Calculator Documentation](https://docs.nvidia.com/cuda/cuda-occupancy-calculator/index.html)

看完要会什么：

- 理解 SM、warp、block 的调度关系
- 理解 occupancy 不是唯一指标，但它解释了很多“卡没跑满”的现象
- 理解寄存器、shared memory、block size 会共同影响可并发度

当天输出：

- 画一张图：
  - `thread -> warp -> block -> SM` 的执行关系

自检问题：

- 为什么 occupancy 不高时，问题不一定出在算力，而可能出在资源约束

先读 3 段，不要一上来整篇硬啃。

先读 CUDA C++ Programming Guide: Hardware Implementation 里的 7.1 SIMT Architecture
再读同一篇里的 7.2 Hardware Multithreading
然后读 CUDA C++ Programming Guide: Occupancy Calculator
最后补一眼 CUDA C++ Best Practices Guide: Occupancy
这篇不是你今天主文，但它会帮你把“occupancy 高不一定快”这件事讲清楚
如果你还想看你清单里那篇，就把 CUDA Occupancy Calculator Documentation 当成辅助材料看
现在它本质上更像历史说明，NVIDIA 也明确把 occupancy calculator 的实践入口转到了 Nsight Compute

### Day 3：GPU 内存层次

看什么：

- [CUDA C++ Programming Guide: Memory Hierarchy](https://docs.nvidia.com/cuda/cuda-c-programming-guide/index.html#memory-hierarchy)
- [NVIDIA Developer Blog: How to Optimize Data Transfers in CUDA C/C++](https://developer.nvidia.com/blog/how-optimize-data-transfers-cuda-cc/)

看完要会什么：

- 区分 register、shared memory、L2、HBM、host memory
- 理解为什么很多问题看起来像“算慢”，本质上是“数据搬得慢”
- 理解 host-device copy 在单机性能中的地位

当天输出：

- 列一张表：
  - `不同内存层次 / 访问特点 / 对性能的影响`

自检问题：

- 为什么 GPU 任务经常受制于 memory bandwidth，而不是纯 FLOPS

### Day 4：用 profiler 看一次 kernel 行为

看什么：

- [Nsight Systems Documentation](https://docs.nvidia.com/nsight-systems/)
- [Nsight Compute Documentation](https://docs.nvidia.com/nsight-compute/)

看完要会什么：

- 理解 Nsight Systems 和 Nsight Compute 的分工
- 知道 timeline、kernel、memcpy、stall 等基础概念
- 能把“GPU 利用率低”拆成 launch、copy、kernel、同步几个方向排查

当天输出：

- 写一段排查框架：
  - `看到 GPU 利用率低，我会先看哪 4 类信号`

自检问题：

- 为什么 `nvidia-smi` 的利用率不能替代 profiler

### Day 5：阶段复盘

做什么：

- 回头把 Day 1-4 串起来
- 用一页图把 `host -> kernel launch -> GPU execute -> memory access` 串起来

当天输出：

- 一页总结：
  - `CUDA 执行模型如何决定单机节点分析方式`

自检问题：

- 如果模型跑得慢，你会怎么区分是算子问题、内存问题还是调度问题

## 第 2 周：建立单机硬件拓扑直觉

### Day 6：HBM、PCIe 与 host-device 数据路径

看什么：

- [NVIDIA H100 Tensor Core GPU Architecture](https://resources.nvidia.com/en-us-tensor-core/nvidia-tensor-core-gpu-datasheet)
- [CUDA Best Practices Guide: Data Transfer](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#data-transfer-between-host-and-device)

看完要会什么：

- 理解 HBM 是设备侧高带宽内存
- 理解 PCIe 是 host-device 和部分 device-device 的关键通道
- 理解为什么数据路径选择会直接影响单机推理和训练吞吐

当天输出：

- 写一段说明：
  - `为什么同样是单机，host-device 路径也会成为瓶颈`

自检问题：

- 为什么“算在 GPU 上”不等于数据就天然在 GPU 上

### Day 7：NVLink 与 NVSwitch

看什么：

- [NVIDIA NVLink Overview](https://www.nvidia.com/en-us/data-center/nvlink/)
- [NVIDIA NVSwitch Overview](https://www.nvidia.com/en-us/data-center/nvlink/nvswitch/)

看完要会什么：

- 理解 NVLink 和 PCIe 的角色差异
- 理解 NVSwitch 在多卡互联里的意义
- 理解单机多卡拓扑为什么会影响模型并行和推理部署建议

当天输出：

- 画一张图：
  - `PCIe / NVLink / NVSwitch` 在单机里的大致位置关系

自检问题：

- 为什么两台“都是 8 卡”的机器，适合的部署方式可能完全不同

### Day 8：看懂拓扑图和 `nvidia-smi topo -m`

看什么：

- [NVIDIA System Management Interface](https://docs.nvidia.com/deploy/nvidia-smi/index.html)
- 补充阅读：实际机器上的 `nvidia-smi topo -m` 输出

看完要会什么：

- 能读懂 GPU、CPU、NIC 之间的大致距离关系
- 理解 `PIX / PXB / PHB / NV# / SYS` 这类拓扑标记的工程意义
- 知道单机部署建议必须考虑 GPU 之间和 GPU 到 NIC 的局部性

当天输出：

- 选一台机器，写一段拓扑解读：
  - `这台机器适合什么样的多卡推理部署`

自检问题：

- 为什么拓扑图是部署建议的输入，不是“运维附属信息”

### Day 9：NUMA、CPU pinning 与数据装载路径

看什么：

- [Linux kernel NUMA documentation](https://www.kernel.org/doc/html/latest/admin-guide/mm/numa_memory_policy.html)
- [PyTorch Performance Tuning Guide](https://docs.pytorch.org/tutorials/recipes/recipes/tuning_guide.html)

看完要会什么：

- 理解 NUMA 的基本概念
- 理解 CPU pinning 对 dataloader、host preprocessing、network thread 的意义
- 理解为什么“GPU 忙不起来”有时是 CPU 栈和内存局部性问题

当天输出：

- 写一段说明：
  - `为什么单机 GPU 问题经常要回头看 CPU 和 NUMA`

自检问题：

- 为什么一个 GPU 推理服务的瓶颈可能出在 CPU 亲和性和 host 预处理

### Day 10：阶段复盘

做什么：

- 回头把 Day 6-9 串起来
- 用一页图把 `CPU / NUMA / PCIe / GPU / NVLink / NIC` 串起来

当天输出：

- 一页总结：
  - `单机拓扑如何影响 AI 工作负载部署`

自检问题：

- 如果让你给一台 8 卡机器做部署建议，你第一步会收集哪些拓扑信息

## 第 3 周：建立 runtime 隔离与资源共享认知

### Day 11：MIG

看什么：

- [NVIDIA Multi-Instance GPU User Guide](https://docs.nvidia.com/datacenter/tesla/mig-user-guide/)

看完要会什么：

- 理解 MIG 是硬件级分区能力
- 理解 MIG 对显存、SM、隔离性的影响
- 理解什么场景适合 MIG，什么场景不适合

当天输出：

- 写一段说明：
  - `为什么 MIG 是资源切分能力，不是万能共享方案`

自检问题：

- 为什么启用 MIG 后，单卡利用率问题可能变成容量规划问题

### Day 12：time-slicing 与 MPS

看什么：

- [NVIDIA Kubernetes Device Plugin](https://github.com/NVIDIA/k8s-device-plugin)
- [NVIDIA Multi-Process Service Documentation](https://docs.nvidia.com/deploy/mps/index.html)

看完要会什么：

- 理解 time-slicing、MPS、MIG 的边界差异
- 理解共享 GPU 不等于隔离 GPU
- 理解为什么不同共享机制对应不同的稳定性、性能和多租户风险

当天输出：

- 列一张对比表：
  - `MIG / time-slicing / MPS` 的隔离性、性能和适用场景

自检问题：

- 为什么“让多个 Pod 共用一张卡”背后其实有多种完全不同的语义

### Day 13：PyTorch allocator 与显存行为

看什么：

- [PyTorch CUDA semantics](https://pytorch.org/docs/stable/notes/cuda.html)
- [PyTorch memory management](https://pytorch.org/docs/stable/notes/cuda.html#memory-management)

看完要会什么：

- 理解 allocated、reserved、cached 的区别
- 理解为什么显存没满也可能 OOM
- 理解 allocator 行为、碎片化和真实容量不足的区别

当天输出：

- 写一段说明：
  - `为什么 GPU OOM 不一定等于显存真的不够`

自检问题：

- 为什么“还有空余显存”与“下一次分配一定成功”不是一回事

### Day 14：独立分析一次 GPU OOM

做什么：

- 找一个真实 OOM case，哪怕是本地复现的小 case
- 按“模型大小 / batch / sequence / KV cache / allocator / fragmentation / leak”做分析

当天输出：

- 写一份排查报告：
  - `这次 GPU OOM 的真正原因是什么`

自检问题：

- 你能否区分“容量不足”“碎片问题”“显存泄漏”“峰值瞬时分配过大”

### Day 15：阶段复盘

做什么：

- 回头把 Day 11-14 串起来
- 形成一张共享与内存行为的认知图

当天输出：

- 一页总结：
  - `单机 GPU 共享与 allocator 行为如何影响稳定性`

自检问题：

- 如果团队线上经常出现 OOM，你会先去核对哪些 runtime 和资源配置

## 第 4 周：建立单机观测与部署建议能力

### Day 16：DCGM 指标体系

看什么：

- [NVIDIA DCGM Documentation](https://docs.nvidia.com/datacenter/dcgm/latest/)
- [dcgm-exporter](https://github.com/NVIDIA/dcgm-exporter)

看完要会什么：

- 知道 DCGM 能观测哪些 GPU 指标
- 理解显存、SM、功耗、温度、PCIe、XID 等指标的大致意义
- 理解为什么“只看 GPU 利用率”远远不够

当天输出：

- 列一张指标表：
  - `指标 / 含义 / 异常时可能意味着什么`

自检问题：

- 为什么同样是 GPU 利用率低，根因可能是完全不同的

### Day 17：把指标与现象映射起来

做什么：

- 选 5 个常见现场：
  - GPU 利用率低
  - GPU OOM
  - 吞吐上不去
  - p99 延迟高
  - 多卡效率差

当天输出：

- 列一张映射表：
  - `现象 -> 先看哪些指标 -> 可能的根因`

自检问题：

- 你能否把“指标异常”翻译成“硬件 / runtime / workload”三个方向的排查路径

### Day 18：基于拓扑做推理部署建议

做什么：

- 假设有 4 卡或 8 卡机器
- 分别给出以下工作负载的部署建议：
  - 单模型高吞吐推理
  - 多模型共享推理
  - 长上下文推理
  - LoRA adapter 托管

当天输出：

- 写一页建议：
  - `基于单机多卡拓扑的推理部署建议模板`
  - 参考展开文档：[Day 18：基于单机多卡拓扑的推理部署建议模板](./day18-topology-inference-deployment-template.md)

自检问题：

- 为什么不同推理 workload 对“卡是否相邻”“是否共享 NVLink”“是否靠近 NIC”关注点不同

### Day 19：把单机节点问题翻译成 infra 语言

做什么：

- 把前 3 周内容翻译成平台语言

当天输出：

- 写一篇 500-800 字说明：
  - `为什么单机 GPU 节点问题不能只看“GPU 利用率”`

自检问题：

- 如果让你给只懂 K8s 的 infra 团队讲单机 GPU 节点问题，你能否把拓扑、显存、allocator、NUMA、共享模式讲清楚

### Day 20：阶段总复盘

做什么：

- 回头把整个 4 周内容串起来
- 形成你自己的单机 GPU 节点分析框架

当天输出：

- 画一张综合图，至少包含：
  - CUDA 执行模型
  - HBM / PCIe / NVLink / NVSwitch
  - NUMA / CPU pinning
  - MIG / MPS / time-slicing
  - allocator / OOM
  - DCGM 指标

阶段目标判断：

- 你是否已经能独立分析一次 GPU OOM
- 你是否已经能区分“显存不足”和“显存碎片 / allocator 行为问题”
- 你是否已经能基于单机多卡拓扑给出推理部署建议

## 3. 这一阶段要刻意形成的能力

### 能力 1：从“看现象”升级为“看路径”

不要把问题粗糙地归因为：

- GPU 忙
- GPU 不忙
- 显存满了

要学会画路径：

- 请求或 batch 是怎么进来的
- 数据先落在 CPU 还是 GPU
- 经过哪条 host-device 路径
- 在 GPU 上是算不满、搬不动，还是被共享机制限制了

### 能力 2：从“单卡视角”升级为“节点视角”

很多问题不是单张卡内部的问题，而是节点内部的局部性问题：

- GPU 到 GPU 的距离
- GPU 到 NIC 的距离
- GPU 到 CPU socket 的距离
- dataloader 和 worker 线程跑在哪个 NUMA node

### 能力 3：从“会看指标”升级为“能解释指标”

看到指标后，你要能继续追问：

- 这是容量问题、带宽问题、调度问题还是 allocator 行为问题
- 这是工作负载本身决定的，还是 runtime 配置导致的
- 这是偶发尖峰，还是架构性瓶颈

## 4. 这阶段结束后的下一跳

完成这一阶段后，你应该能更自然地进入路线图里的后续阶段：

- 进入 `5.3 第 3 阶段：打通训练运行时`
  - 因为你已经理解显存、拓扑、通信路径和 checkpoint 的单机基础
- 进入 `5.4 第 4 阶段：打通推理运行时`
  - 因为你已经理解推理部署为什么会被 KV cache、拓扑和共享机制限制
- 进入 `5.5 第 5 阶段：升级 K8s AI 编排能力`
  - 因为你已经能把 GPU 节点问题翻译成真正的调度和隔离问题
