# Day 4：用 Profiler 看一次 Kernel 行为

## 1. 今天到底在学什么

Day 4 不是学会点几个 profiler 按钮。

今天真正要建立的是一种排查思路：

- GPU 利用率低，到底是没发出足够的活
- 还是活发出去了，但卡在 copy
- 还是 kernel 本身效率不高
- 还是同步把流水线打断了

站在 AI Infra 视角，这一天的目标不是成为性能分析专家，而是建立一套单机 GPU 问题的第一层拆解框架：

- 先看时间花在哪
- 再看 GPU 忙在什么
- 最后再判断是 launch、copy、kernel 还是同步的问题

---

## 2. 今天读哪些资料

主文档：

- [Nsight Systems Documentation](https://docs.nvidia.com/nsight-systems/)
- [Nsight Compute Documentation](https://docs.nvidia.com/nsight-compute/)

建议阅读方式：

- `Nsight Systems` 先看它是做什么的，不要先陷进所有功能页
- `Nsight Compute` 先理解它和 Systems 的分工，再看 kernel 级指标

如果你今天时间有限，只抓住下面两句话就够：

- `Nsight Systems` 负责看全局时间线
- `Nsight Compute` 负责看单个 kernel 细节

---

## 3. 推荐阅读顺序

不要两边一起看。今天按“先全局、再局部”的顺序学最顺。

### 第一步：先看 Nsight Systems

先回答一个问题：

- `整个程序的时间，到底花在了哪里`

你今天看 Systems，不是为了掌握所有菜单，而是为了理解它的核心视角：

- timeline
- CPU 线程活动
- CUDA API 调用
- kernel 执行
- memcpy
- synchronization

你可以先把它理解成：

`Nsight Systems 是一个全局航拍图。`

它帮你回答的是：

- 程序有没有把 GPU 喂起来
- CPU 和 GPU 有没有并行起来
- 是不是大量时间浪费在等待、同步、空洞时间上

### 第二步：再看 Nsight Compute

然后再回答第二个问题：

- `某一个 kernel 自己为什么跑得不够好`

Nsight Compute 的视角更近，它不是看整个程序，而是盯一个 kernel 的内部指标，比如：

- occupancy
- memory throughput
- stall reasons
- instruction 执行情况

你可以把它理解成：

`Nsight Compute 是显微镜。`

它告诉你：

- 这个 kernel 是 compute-bound 还是 memory-bound
- 是不是访存拖住了
- 是不是 warp 在大量 stall
- occupancy 为什么不高

### 第三步：把两者关系串起来

今天一定要形成这个顺序：

1. 先用 `Nsight Systems` 找问题大头
2. 再用 `Nsight Compute` 看热点 kernel 的细节

不要反过来。  
因为如果程序一半时间都花在 memcpy 或同步上，你一上来钻 kernel 细节，方向就偏了。

---

## 4. 你今天要先建立的总框架

看到 `GPU 利用率低`，不要直接说“kernel 太慢”或者“卡没吃满”，先按这 4 类信号拆：

### 1. Launch 问题

看什么：

- kernel launch 是否太碎
- CPU 是否来不及持续提交工作
- GPU 时间线上是否有很多空洞

这类问题通常长这样：

- kernel 很多，但每个都很短
- CUDA API 调用很密，但 GPU 轨道不饱满
- CPU 线程可能成了供给瓶颈

通俗讲：

`不是 GPU 算不动，而是没人持续给它喂活。`

### 2. Copy 问题

看什么：

- HtoD / DtoH memcpy 时间占比
- copy 是否频繁而碎片化
- copy 和 compute 是否能 overlap

这类问题通常长这样：

- 时间线上 memcpy 很多
- kernel 本身不长，但前后总要等 copy
- GPU 利用率不高，其实是在等数据

通俗讲：

`不是算慢，而是数据还在路上。`

### 3. Kernel 问题

看什么：

- 哪个 kernel 最耗时
- occupancy 是否过低
- memory throughput 是否已接近上限
- stall 主要发生在哪

这类问题通常长这样：

- 程序整体结构没问题
- 但热点 kernel 自己效率差
- 可能是 memory-bound，也可能是资源约束导致并发不够

通俗讲：

`活已经送到 GPU 了，但这个 kernel 自己吃不满硬件。`

### 4. Synchronization 问题

看什么：

- 有没有大量 `cudaDeviceSynchronize`
- stream 之间是不是被强制串行
- CPU 是否在等 GPU，GPU 是否也在等 CPU

这类问题通常长这样：

- 时间线上有很多明显等待区间
- 明明有并行潜力，但执行被人为切断

通俗讲：

`不是资源不够，而是流水线被同步点打断了。`

---

## 5. Nsight Systems 到底看什么

你今天看 Nsight Systems，只抓 5 个概念。

### 1. Timeline

这是最核心的视图。

它会把 CPU、CUDA API、memcpy、kernel、同步事件放到一条时间线上。  
你用它回答：

- 时间花在哪
- 哪些动作是串行的
- 哪些动作是并行的
- GPU 有没有空转

如果 Day 4 你只能学一个视图，就学 timeline。

### 2. Kernel

在 Systems 里，kernel 是“某个 GPU 计算任务被执行的时间片”。  
你不需要先看细节，只先看：

- 多不多
- 长不长
- 连不连续

如果 kernel 很碎、很短，常见问题是 launch 开销和调度供给不足。  
如果 kernel 很长，再去看它是否是热点。

### 3. Memcpy

这就是数据拷贝轨道。

重点看：

- `HtoD`
- `DtoH`
- 有多少次
- 每次大小是不是很碎
- 和 kernel 是否重叠

如果 copy 占了很多 timeline，GPU 利用率低很可能不是算力问题。

### 4. CPU / CUDA API

这里要看：

- CPU 线程是不是忙在调 CUDA API
- launch 是否过于频繁
- CPU 是否阻塞在同步调用上

这一步会帮你识别：

- 供给问题
- 同步问题
- runtime 调用本身是否成瓶颈

### 5. Gaps

最容易被忽略的是“空洞时间”。

时间线里 GPU 轨道如果有很多空白，说明：

- 没有活
- 活没及时提交
- 或者被同步切断了

很多“GPU 利用率低”的答案，其实就藏在这些空白里。

---

## 6. Nsight Compute 到底看什么

你今天看 Nsight Compute，不是为了记所有 metric，而是抓 4 个方向。

### 1. Occupancy

它回答：

- 一个 SM 上活跃 warp 多不多
- 是否被寄存器、shared memory、block size 限制住了

如果 occupancy 很低，你就要往资源约束方向想。

### 2. Memory Throughput

它回答：

- kernel 是否主要受内存带宽限制
- global memory / L2 / shared memory 路径负载如何

如果吞吐已经很高，而计算单元没满，说明大概率是 memory-bound。

### 3. Stall Reasons

这是 Day 4 很重要的概念。

`stall` 的意思很简单：

`warp 本来想继续执行，但当前在等某种条件满足，所以停住了。`

可能在等：

- 内存返回
- 依赖数据准备好
- 可发射资源
- 同步条件

你现在不用背所有 stall 分类，只要知道：

- stall 多，说明 GPU 不是一直在顺畅推进
- stall 的原因会告诉你瓶颈在访存、依赖、资源还是调度

### 4. 热点 Kernel

Nsight Compute 最值钱的使用方式不是“看所有 kernel”，而是：

- 先找最耗时的那几个
- 再精看它们

不然你会淹没在指标里。

---

## 7. 这两个工具怎么分工

这是 Day 4 最重要的一页话。

### Nsight Systems 解决什么问题

它解决的是：

- 程序整体是不是把 GPU 用起来了
- 时间是花在 CPU、copy、kernel 还是同步
- 是否存在流水线空洞
- kernel 和 memcpy 有没有重叠

一句话：

`Systems 看全局结构。`

### Nsight Compute 解决什么问题

它解决的是：

- 某个 kernel 内部为什么效率一般
- occupancy 为什么不高
- memory throughput 和 stall 到底说明什么
- 这个 kernel 的瓶颈到底是算力、带宽还是资源约束

一句话：

`Compute 看单点细节。`

### 最容易犯的错误

一上来先开 Nsight Compute，然后钻一个 kernel 指标半天。  
这很容易南辕北辙。

正确顺序是：

- 先 `Systems`
- 后 `Compute`

---

## 8. 今天读完你必须会的东西

### 1. 知道 Nsight Systems 和 Nsight Compute 的区别

最低标准：

- `Nsight Systems`：看时间线、看整体流程、看 CPU/GPU/拷贝/同步关系
- `Nsight Compute`：看单个 kernel 的细节指标

### 2. 知道 timeline、kernel、memcpy、stall 是什么

最低标准：

- `timeline`：把所有重要动作按时间排开
- `kernel`：GPU 上执行的一段计算
- `memcpy`：host 和 device 或 device 之间的数据拷贝
- `stall`：warp 因等待而停住，没有顺畅前进

### 3. 能把 GPU 利用率低拆成 4 个方向

也就是：

- launch
- copy
- kernel
- synchronization

这就是今天的核心产出。

---

## 9. 为什么 `nvidia-smi` 不能替代 profiler

这是今天的自检题核心。

`nvidia-smi` 给你的只是一个很粗的结果，比如：

- 利用率高不高
- 显存用了多少

但它不会告诉你：

- 时间到底花在哪
- GPU 低利用率是因为没活、等 copy、等同步，还是 kernel 自己效率低
- 哪个 kernel 是热点
- warp 为什么 stall

你可以把它理解成：

- `nvidia-smi` 是体温计
- `profiler` 是 CT + 化验单

体温高低能告诉你“有事”或“没事”，  
但不能告诉你病因。

所以 `nvidia-smi` 适合做粗观测，  
不适合做性能归因。

---

## 10. 今天建议怎么学

如果你有 90 到 120 分钟，建议这样分配。

### 第 1 段：20 分钟

先看 Nsight Systems 文档里的产品定位和 timeline 相关内容。  
只回答一个问题：

- `它是看全局什么关系的`

### 第 2 段：20 分钟

看 Nsight Compute 文档里的产品定位和核心指标说明。  
只回答一个问题：

- `它是如何看单个 kernel 的`

### 第 3 段：20 分钟

把两个工具做对比笔记，写出：

- 什么问题先用 Systems
- 什么问题再用 Compute

### 第 4 段：20 分钟

围绕 `timeline / kernel / memcpy / stall` 四个词，各写一句你自己的定义。

### 第 5 段：20 分钟

写今天的输出：

- `看到 GPU 利用率低，我会先看哪 4 类信号`

---

## 11. 今天的输出怎么写

你可以直接按这版写：

`看到 GPU 利用率低，我会先看 4 类信号：第一，launch 信号，看 CPU 是否持续给 GPU 提交了足够多的工作，时间线上有没有很多空洞；第二，copy 信号，看 HtoD/DtoH memcpy 是否占了大量时间，数据传输是否频繁且无法和计算重叠；第三，kernel 信号，看热点 kernel 是否 occupancy 低、memory-bound 或存在大量 stall；第四，同步信号，看是否存在 cudaDeviceSynchronize、流串行化或 CPU/GPU 相互等待，导致流水线被打断。` 

---

## 12. 今天最容易踩的坑

### 坑 1：把 `nvidia-smi` 利用率当成完整答案

不是。  
它只能告诉你结果，不能告诉你原因。

### 坑 2：先看 kernel 微观指标，不看整体时间线

如果大头在 copy 或同步，你会直接看错方向。

### 坑 3：把所有 kernel 都分析一遍

先找热点，再深看。  
否则信息太多，没有重点。

### 坑 4：看到 GPU 不忙，就默认是算力没吃满

很多时候 GPU 不忙，是因为：

- 没活
- 活没及时送到
- 数据没到
- 被同步卡住了

---

## 13. AI Infra 视角下，这一天最重要的结论

Day 4 最重要的不是学会 profiler 工具名，而是形成这个判断：

`GPU 利用率低，是一个现象，不是原因。`

真正的工程动作应该是：

- 先看整体时间分布
- 再定位热点阶段
- 再深挖单个 kernel

这就是为什么 AI Infra 做单机分析时，必须同时具备：

- 时间线视角
- 数据路径视角
- kernel 微观视角

---

## 14. 今天读完后的最低达标标准

如果今天结束时，你能清楚回答下面 5 个问题，就算达标：

- `Nsight Systems` 和 `Nsight Compute` 分别是干什么的
- `timeline`、`kernel`、`memcpy`、`stall` 分别是什么意思
- 为什么分析 GPU 低利用率要先看 Systems 再看 Compute
- 为什么 `nvidia-smi` 不能替代 profiler
- 遇到 GPU 利用率低时，你会先从哪 4 类信号开始排查
