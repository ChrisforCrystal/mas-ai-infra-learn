# AI 集群数据面学习清单

## 1. 这份清单怎么用

这份清单对应你路线图里的 `3.6 第六层：AI 集群数据面`，目标不是把网络、存储、checkpoint、推理分发分别学成一个独立专业，而是在 `2 周 / 10 天` 内建立足够支撑 AI Infra 判断的数据面直觉。

这一阶段的核心问题不是“会不会背概念”，而是：

- 训练变慢时，问题到底卡在 `网 / 盘 / checkpoint`
- 推理冷启动慢时，问题到底卡在 `镜像 / 权重分发 / 本地预热 / cache`
- 为什么同样都是 GPU 集群，训练更容易先卡通信，推理更容易先卡权重和热副本
- 为什么数据面问题不能只看单点指标，而要结合任务生命周期看

这一阶段学完后，你至少要具备 3 个能力：

- 能判断 AI 集群是卡在网、卡在盘、卡在 checkpoint 还是卡在权重分发
- 能设计面向训练与推理的分层缓存体系
- 能把数据面性能与任务生命周期整合考虑，而不是只盯着 GPU 利用率

建议节奏：

- 不按技术名词发散，而按 `数据路径` 学
- 每天必须有输出，哪怕只有一张路径图或一段 200 字说明
- 读资料时只问一个问题：
  - `这个知识点会如何改变我对训练、推理和数据路径瓶颈的判断`

建议先记住 4 条核心路径：

1. `GPU-GPU / GPU-NIC` 路径
2. `GPU-Storage` 路径
3. `Checkpoint` 路径
4. `镜像 / 权重 / 热缓存` 路径

你只要把这 4 条路径学明白，AI 集群数据面就不再是散的。

---

## 2. 两周执行计划

## 第 1 周：先建立网络与存储路径直觉

### Day 1：先画出训练与推理的数据面全景

看什么：

- 你自己的训练和推理链路图
- [NVIDIA GPU Operator: GPUDirect RDMA and GPUDirect Storage](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html)

看完要会什么：

- 能把训练和推理分别拆成 `请求/step -> 数据进入 -> GPU计算 -> 状态/结果输出`
- 知道 AI 集群数据面不只是网络，还包括存储、checkpoint、权重分发和预热

当天输出：

- 画两张图：
  - `训练 step 的数据路径`
  - `推理 request 的数据路径`

自检问题：

- 一次训练 step 和一次推理请求，分别会经过哪些“搬数据”的环节

### Day 2：RDMA / RoCE / IB 的工程直觉

看什么：

- [NVIDIA GPUDirect RDMA Overview](https://docs.nvidia.com/cuda/gpudirect-rdma/)
- 你们内部或公开的 RoCE / IB 基础材料

看完要会什么：

- 理解 `IB` 是网络体系，`RoCE` 是基于以太网的 RDMA，`RDMA` 是远程直接内存访问方式
- 理解分布式训练为什么首先吃通信路径质量

当天输出：

- 写一段说明：
  - `为什么训练集群经常不是先卡 GPU，而是先卡通信`

自检问题：

- 为什么 all-reduce 慢，很多时候不是算子慢，而是网络和数据路径不对

### Day 3：GPUDirect RDMA 到底减少了什么绕路

看什么：

- [NVIDIA GPUDirect RDMA User Manual](https://docs.nvidia.com/networking/display/gpudirectrdmav18)
- [NVIDIA GPU Operator: GPUDirect RDMA and GPUDirect Storage](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html)

看完要会什么：

- 理解 GPU 到 NIC 的数据为什么不想总经过 CPU bounce buffer
- 理解 `GPUDirect RDMA` 解决的是 GPU 显存到网卡的数据直达能力

当天输出：

- 写一段说明：
  - `没有 GPUDirect RDMA 时，数据多绕了哪一圈`

自检问题：

- 为什么同样是 RDMA，开没开 GPUDirect RDMA，训练通信表现会明显不一样

### Day 4：对象存储、并行文件系统、local cache 的分工

看什么：

- 你们现网存储架构资料
- 补对象存储、并行文件系统、local NVMe cache 的基础概念资料

看完要会什么：

- 区分：
  - 对象存储：便宜、耐久、吞吐大，但不适合高频小 IO
  - 并行文件系统：适合训练共享数据和高并发读写
  - local NVMe cache：适合把热数据和热权重拉近到节点

当天输出：

- 列一张表：
  - `对象存储 / 并行文件系统 / local cache` 的优缺点和典型用途

自检问题：

- 为什么不能直接把所有训练数据和权重都从对象存储硬读到训练进程里

### Day 5：GPUDirect Storage 和“卡在盘”怎么判断

看什么：

- [NVIDIA GPUDirect Storage Overview Guide](https://docs.nvidia.com/gpudirect-storage/overview-guide/index.html)
- [NVIDIA GPUDirect Storage Design Guide](https://docs.nvidia.com/gpudirect-storage/design-guide/)

看完要会什么：

- 理解 `GPUDirect Storage` 是让存储到 GPU 的数据路径更短
- 理解什么时候任务瓶颈其实是数据加载和存储，而不是计算本身

当天输出：

- 写一段排查框架：
  - `我怎么区分任务是在卡盘、卡 host copy，还是卡 GPU 算`

自检问题：

- 为什么 GPU 利用率低，未必是 GPU 不够强，可能是盘和 copy 链路没喂上

---

## 第 2 周：把 checkpoint、权重分发和缓存体系串起来

### Day 6：Checkpoint pipeline 是训练数据面的核心

看什么：

- [PyTorch Distributed Checkpoint Documentation](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html)
- [PyTorch Distributed Checkpoint Recipe](https://docs.pytorch.org/tutorials/recipes/distributed_checkpoint_recipe.html)
- [分布式checkpoint.md](./分布式checkpoint.md)

看完要会什么：

- 理解 checkpoint 不是“顺手存个文件”，而是训练吞吐和故障恢复之间的平衡
- 理解 `local staging -> async flush -> remote durable store` 这种 pipeline 思想

当天输出：

- 画一张图：
  - `训练进程 -> local staging -> async flush -> remote store`

自检问题：

- 为什么 checkpoint 做不好，训练会看起来稳定，实际上持续拖慢吞吐

### Day 7：权重分发、镜像预热、模型预热

看什么：

- 你们内部模型发布和镜像分发流程
- [推理运行时与服务数据面学习清单.md](./推理运行时与服务数据面学习清单.md)

看完要会什么：

- 理解推理启动慢，很多时候不是服务逻辑问题，而是：
  - 镜像大
  - 权重大
  - 权重拉取慢
  - 本地没热缓存
- 理解 `image warm / weight warm / cache warm` 是三件不同的事

当天输出：

- 列一张表：
  - `镜像预热 / 权重预热 / cache 预热` 分别解决什么问题

自检问题：

- 为什么一个副本 Ready 不等于它已经是热副本

调度 -> 拉镜像 -> 起容器 -> 拉权重 -> 权重加载 -> GPU 初始化 -> cache 热身 -> traffic ready

### Day 8：训练和推理的数据面缓存体系

看什么：

- 回看前 1-7 天笔记
- 配合你自己的训练和推理链路

看完要会什么：

- 能设计一套简单分层缓存：
  - 远端对象存储
  - 共享文件系统
  - 节点本地 NVMe
  - 内存页缓存
  - GPU 显存热数据或热权重

当天输出：

- 画两张缓存层次图：
  - `训练缓存层次`
  - `推理缓存层次`

自检问题：

- 为什么训练和推理都要缓存，但缓存目标完全不一样

### Day 9：建立 AI 集群数据面排障树

看什么：

- 回看前 1-8 天
- 配合你们线上常见问题单

看完要会什么：

- 能把问题先分成 4 类：
  - `卡网`
  - `卡盘`
  - `卡 checkpoint`
  - `卡权重分发 / 预热`

当天输出：

- 写一页排障树：
  - `训练慢 / 推理冷启动慢 / checkpoint 拖慢训练 / 权重分发慢` 分别怎么查

自检问题：

- 为什么 AI 集群问题如果只看 GPU 利用率，几乎一定会误判

### Day 10：阶段复盘，形成你的 AI 集群数据面方法论

做什么：

- 回头把 Day 1-9 串起来
- 形成一张总图：
  - `网络 -> 存储 -> checkpoint -> 权重分发 -> 缓存 -> 生命周期`

当天输出：

- 一页总结：
  - `我如何判断一个 AI 集群是卡在网、卡在盘、卡在 checkpoint 还是卡在权重分发`

自检问题：

- 如果让我给一个训练平台和一个推理平台各提 3 条数据面优化建议，我会分别怎么提

---

## 3. 这一阶段学完后你应该会什么

学完这份清单后，你至少应该具备下面这些能力：

- 看到训练慢，不会只盯着 GPU 算力
- 看到推理冷启动慢，不会只怪镜像大
- 知道什么时候该优先看 RDMA，什么时候该优先看存储路径
- 知道 checkpoint 是训练吞吐设计问题，不只是容灾问题
- 知道推理数据面的核心不是“把服务拉起来”，而是“让副本尽快变热并稳定接流量”

---

## 4. 最后把这 10 天压成 3 个阶段去记

如果你不想按天记，就按下面 3 段去记，最稳：

### 第一段：数据怎么进 GPU

- `RDMA / RoCE / IB`
- `GPUDirect RDMA`
- `GPUDirect Storage`

这一段解决：

- 训练通信为什么慢
- GPU 利用率为什么低
- 为什么数据路径本身就是瓶颈

### 第二段：数据怎么落盘和恢复

- 对象存储
- 并行文件系统
- local NVMe cache
- checkpoint pipeline

这一段解决：

- 训练为什么被 IO 和 checkpoint 拖慢
- 为什么容灾设计会反过来影响吞吐

### 第三段：模型怎么到服务节点并保持热

- 镜像分发
- 权重分发
- 权重预热
- 多级缓存
- 大模型文件生命周期和版本治理

这一段解决：

- 推理副本为什么不热
- 为什么 Ready 了还不能稳定接流量
- 为什么权重分发常常是推理平台的隐藏瓶颈

---

## 5. 一句话总结

这一层真正要建立的，不是单点知识，而是一种判断方式：

**AI 集群数据面不是“网、盘、权重、checkpoint 各学一点”，而是把训练和推理的数据路径拆清楚，再判断问题到底卡在哪一段。**
