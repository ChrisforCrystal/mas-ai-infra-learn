# Day 3：GPU 内存层次学习拆解

## 1. 今天到底在学什么

Day 3 不是背几个 CUDA 内存名词。

今天真正要建立的是 3 个判断：

- 数据现在到底在哪一层
- 数据从哪一层搬到哪一层
- 为什么很多 GPU 任务看起来像“算慢”，本质上其实是“搬慢”

站在 AI Infra 视角，这一天的目标不是去做底层 CUDA 微优化，而是建立一种单机节点判断力：

- 为什么 GPU 利用率不高，不一定是算力没吃满
- 为什么 kernel 时间长，可能是访存问题，不是算子逻辑复杂
- 为什么 host-device copy 在单机训练和推理里经常是隐藏瓶颈

---

## 2. 今天读哪些文章

主文档：

- [CUDA C++ Programming Guide: Memory Hierarchy](https://docs.nvidia.com/cuda/cuda-c-programming-guide/index.html#memory-hierarchy)
- [NVIDIA Developer Blog: How to Optimize Data Transfers in CUDA C/C++](https://developer.nvidia.com/blog/how-optimize-data-transfers-cuda-cc/)

建议补充：

- [CUDA C++ Best Practices Guide: Memory Optimizations](https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/index.html#memory-optimizations)

补充这篇的原因很简单：

- `Programming Guide` 更偏“内存层次是什么”
- `Data Transfers` 博客更偏“host-device copy 为什么贵”
- `Best Practices` 则会帮你把“内存访问为什么影响性能”串得更工程化

如果你今天时间有限，先看前两篇，补充材料可以放到晚上或 Day 4 前扫一遍。

---

## 3. 推荐阅读顺序

不要平均用力，也不要一上来整篇硬啃。今天按下面顺序读最顺。

### 第一步：先读 `Memory Hierarchy` 总览

目标不是抠细节，而是先回答：

- CUDA 里数据一共可能待在哪些地方
- 哪些内存是 thread 私有
- 哪些是 block 内共享
- 哪些是整个 device 范围可访问

这一段你先建立地图，不急着比较性能。

你今天先把这几个层次认出来：

- `register`
- `local memory`
- `shared memory`
- `global memory`
- `L2 cache`
- `host memory`

如果文档里缓存层次没有完全展开，也没关系。你只要知道：

- 计算不是直接面对 HBM
- 中间有更近的层级
- 真正的性能问题常常来自“命中哪一层”

### 第二步：重点读 thread / block 相关的存储语义

这一段要重点分清：

- `register` 是每个 thread 私有的
- `local memory` 名字叫 local，但通常不是“芯片上很近的本地内存”，而是线程私有视角下映射到设备内存的区域
- `shared memory` 是一个 block 内线程共享的高速存储
- `global memory` 是设备范围可访问的大内存

这一段你要解决一个最常见误解：

`local memory` 并不等于“比 global 更快的本地内存”。

它很多时候只是“线程私有，但物理上还是走设备内存路径”的那类访问。这个误解很常见，必须今天就纠正。

### 第三步：带着性能问题再读一次 Memory Hierarchy

这一次你不要只看定义，而是问：

- 哪些层次容量小但快
- 哪些层次容量大但慢
- 哪些层次需要程序员显式管理
- 哪些层次更多依赖硬件缓存和访问模式

这一步你脑子里要开始形成性能顺序：

- `register` 最靠近计算
- `shared memory` 很快，但小，而且按 block 划分
- `L2` 是设备级缓存缓冲层
- `HBM / global memory` 容量大，但访问代价明显更高
- `host memory` 更远，跨 host-device 路径代价更高

### 第四步：读 Data Transfers 那篇博客

这篇不要从 API 用法开始记，而是先抓结论。

重点看：

- 为什么 `host <-> device` copy 代价高
- 为什么“小而频繁”的传输很伤
- 为什么 `pinned memory` 能提高传输效率
- 为什么有时“尽量减少 copy 次数”比“优化单次 copy”更重要

这篇的学习目标不是会写 `cudaMemcpy`，而是理解：

`单机 GPU 的慢，有时候根本发生在 kernel 之前。`

也就是数据还没真正进入 GPU 计算阶段，时间已经花在 host 侧准备和传输了。

### 第五步：如果还有时间，再补 Best Practices 里的 memory optimization

这一部分的作用是帮你把 Day 3 和 Day 4 接起来。

你不用全读，抓住这些关键词就够：

- memory coalescing
- bandwidth
- latency hiding
- pinned memory
- minimize transfer

---

## 4. 每篇文章你到底要抓什么

### A. `Memory Hierarchy` 你要抓什么

不是背定义，而是抓 4 个问题。

#### 1. 数据可能待在哪里

你至少要能说清：

- thread 最近的是 `register`
- block 内协作常用 `shared memory`
- 大部分设备侧数据最终还是在 `global memory / HBM`
- CPU 侧数据在 `host memory`

#### 2. 这些内存是谁在用

- `register`：单个 thread 私有
- `shared memory`：同一个 block 的 thread 共享
- `global memory`：device 上所有 thread 都可能访问
- `host memory`：CPU 侧访问为主，GPU 要通过 host-device 路径拿

#### 3. 哪些层次更快，哪些更大

这是最重要的性能直觉。

- 越靠近执行单元，通常越快、越小
- 越远离执行单元，通常越大、越慢

所以工程上最常见的问题不是“有没有内存”，而是：

`数据访问是不是老是落到更远、更慢的层。`

#### 4. 内存层次为什么会影响 kernel 性能

因为 GPU 计算单元很强，但它们要持续吃到数据才有意义。

如果数据供给跟不上，就会出现：

- 算力单元有空转
- warp 在等内存
- SM 虽然有活，但被访存延迟拖住

这就是“看起来像算慢，其实是搬慢”。

### B. `How to Optimize Data Transfers in CUDA C/C++` 你要抓什么

这篇核心在回答：

`为什么 host-device copy 在单机 GPU 里是一级公民问题。`

重点抓 4 件事。

#### 1. Host-device transfer 很贵

GPU 设备内存带宽很高，但 CPU 到 GPU 的路径不是这个量级。

也就是说：

- GPU 卡内搬数据，和
- CPU 内存搬到 GPU

不是同一个成本级别。

很多单机任务一慢，问题不在 kernel，而在 PCIe / NVLink 路径上的 copy。

#### 2. 小而频繁的 copy 很伤

因为每次传输不只是纯带宽问题，还有调用和传输固定开销。

所以几十次小传输，往往比一次大传输更差。

#### 3. Pinned memory 为什么重要

普通 pageable host memory 在传给 GPU 时，往往需要额外中转或处理。

而 pinned memory 更适合高效 DMA 传输。

所以如果你的 workload 经常做 host-device copy，pinned memory 是必须知道的概念。

#### 4. 减少 copy 次数往往比优化 copy 本身更重要

工程里经常不是“copy API 用得不对”，而是：

- 本来可以少搬一次，结果搬了很多次
- 本来数据可以留在 device，结果来回上下搬
- 本来几个小块能合并，结果碎片化传输

这就是 AI Infra 视角里最有价值的地方：

`优化路径，通常比优化某个 API 调用更重要。`

---

## 5. 今天看完你必须会的东西

看完后，你至少要能不查资料地说清下面这些话。

### 1. `register`、`shared memory`、`L2`、`HBM`、`host memory` 的区别

最低标准：

- `register`：线程私有，最快，容量最小
- `shared memory`：block 内共享，快，但容量有限
- `L2`：设备级缓存层，缓冲对更远内存的访问
- `HBM / global memory`：设备大内存，容量大、带宽高，但比前两层远
- `host memory`：CPU 侧内存，GPU 访问要跨 host-device 路径

### 2. 为什么很多问题不是“算慢”，而是“搬慢”

因为 GPU 不是只看 FLOPS。

如果：

- 数据频繁从 host 往 device 搬
- kernel 大量访问 HBM
- 访存模式差，缓存效果不好
- 算术操作相对数据搬运太少

那么瓶颈很容易先出在 memory bandwidth 或数据路径，而不是算力本身。

### 3. 为什么 host-device copy 在单机节点特别重要

因为单机 GPU 系统里，CPU、内存、PCIe、GPU 不是一个整体平面。

数据如果还在 host 侧，就必须经过 host-device 路径进入 GPU。  
这条路径慢，就会直接影响：

- 训练吞吐
- 推理延迟
- 数据预处理到计算的衔接效率

---

## 6. 建议你今天怎么做笔记

今天不要抄太多原文。建议只做两类笔记。

### 第一类：一张表

表头直接用这 3 列：

- `内存层次`
- `访问特点`
- `对性能的影响`

至少写这几行：

- `register`
- `local memory`
- `shared memory`
- `L2`
- `global memory / HBM`
- `host memory`
- `pinned host memory`

### 第二类：一个判断框架

标题就写：

`看到 GPU 慢时，我怎么判断是算慢还是搬慢`

你可以按下面 4 个方向写：

- 数据是不是还在 host 侧
- host-device copy 是否频繁
- kernel 是否主要在打 HBM 带宽
- 算子是不是 arithmetic intensity 太低

---

## 7. 今天最容易踩的坑

### 坑 1：把 `local memory` 理解成“很近很快”

不是。  
它是线程私有视角的存储，不代表物理位置更近。很多时候性能上并不便宜。

### 坑 2：觉得 HBM 已经很快，所以不会是瓶颈

错。  
HBM 确实很快，但 GPU 算力增长更猛，很多 kernel 很容易先撞到 memory bandwidth。

### 坑 3：觉得数据一旦在 GPU 上，问题就只剩算力

错。  
数据即使已经在 device 上，也仍然可能受：

- 访存模式
- 缓存命中
- 带宽上限
- shared memory 利用方式

这些因素限制。

### 坑 4：只盯 kernel，不看 copy

很多单机问题，GPU 慢不是 kernel 本身差，而是：

- 前处理太重
- host-device copy 太多
- pipeline 没把传输和计算衔接好

---

## 8. AI Infra 视角下，这一天最重要的结论

Day 3 最重要的不是记住“哪层比哪层快多少倍”，而是形成下面这个判断：

`单机 GPU 的性能问题，本质上是计算路径和数据路径共同决定的。`

也就是说你以后看一个训练或推理系统，不能只问：

- GPU 算得快不快

还要问：

- 数据在哪里
- 数据搬了几次
- 主要流量压在哪一层内存
- host-device 路径是不是已经成瓶颈

这就是为什么 AI Infra 不能只盯 FLOPS，也必须盯 bandwidth、copy、memory hierarchy。

---

## 9. 今天的自检题怎么答

题目是：

`为什么 GPU 任务经常受制于 memory bandwidth，而不是纯 FLOPS`

推荐答案：

因为很多 GPU 任务不是纯计算堆满的理想场景，而是需要持续把数据从更远的内存层级搬到更近的执行位置。  
如果单位计算对应的数据访问很多，或者访存模式不好，那么瓶颈会先出现在数据供给能力上，也就是 memory bandwidth，而不是先出现在算力上限上。  
所以看起来像“GPU 没跑满”，本质上常常是 memory-bound，不是 compute-bound。

---

## 10. 今天读完后的最低达标标准

如果今天结束时，你能清楚回答下面 5 个问题，就算达标：

- `register`、`shared memory`、`HBM`、`host memory` 分别是什么
- 为什么 `local memory` 不能望文生义
- 为什么很多 kernel 会 memory-bound
- 为什么 host-device copy 是单机性能的重要组成部分
- 为什么 AI Infra 看 GPU 性能必须同时看计算和数据路径
