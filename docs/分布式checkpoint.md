下面这张图我改成中文了。你先盯住中间两步：**“按当前并行形态做加载计划”** 和 **“重分片/重映射”**。难点基本都在这。

```mermaid
flowchart TD
    A["存储中的 Checkpoint<br/>模型分片<br/>优化器分片<br/>调度器/GradScaler<br/>RNG 与数据进度<br/>元数据(旧 world size、旧布局)"]
    B["初始化当前训练环境<br/>当前 world size<br/>process group<br/>FSDP/DDP 包装<br/>创建空模型与空优化器"]
    C["读取元数据<br/>保存时是什么形态<br/>full 还是 sharded<br/>旧 world size 是多少"]
    D["生成加载计划<br/>旧分片如何映射到当前 rank<br/>每个 rank 该读取哪些字节"]
    E["各 rank 读取本地需要的数据块"]
    F["重分片 / 重映射<br/>把旧 shard 布局<br/>转换成当前 shard 布局"]
    G["恢复模型状态<br/>把当前参数 shard 写回模型"]
    H["恢复优化器状态<br/>把动量/二阶矩等状态对齐到当前参数"]
    I["恢复运行时状态<br/>global step<br/>lr scheduler<br/>grad scaler<br/>RNG<br/>sampler 进度"]
    J["一致性检查<br/>各 rank key 是否一致<br/>是否缺参/错参<br/>训练轨迹是否接得上"]
    K["继续训练"]

    A --> C
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    G --> I
    H --> I
    I --> J
    J --> K
```

**每一步到底在恢复什么，从哪里恢复**

1. `初始化当前训练环境`
   这里不是从 checkpoint 恢复，而是你先自己把“舞台”搭起来。
   你要先有：

- 当前的 `process group`
- 当前的 `world size`
- 当前的模型定义
- 当前的 FSDP/DDP 包装方式
- 当前的 optimizer/scheduler/scaler 对象

原因是 DCP 的 `load()` 是 **in-place load**。PyTorch 官方文档明确说了，load 之前目标 tensor 要先在目标设备上分配好，DCP 会把数据写进你已经准备好的 state dict 里，而不是凭空帮你造一个活对象。[DCP docs](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html)

2. `读取元数据`
   这一步是从 checkpoint 目录里读“说明书”。
   要知道：

- 这是哪个 checkpoint
- 保存时是 `full state dict` 还是 `sharded state dict`
- 保存时的 world size
- key 命名和参数布局信息
- 文件分布在哪些 rank 文件里

这一步决定后面能不能正确做 load plan。

3. `生成加载计划`
   这一步是分布式恢复最值钱的部分。
   系统会根据：

- checkpoint 里的旧 shard 信息
- 当前模型 `state_dict()` 里提供的当前 shard 信息
- 当前 world size / 当前 rank

算出：

- 当前 rank 需要去哪些文件读哪些块
- 这些块读回来后该落到当前参数的哪个偏移位置

PyTorch 官方教程明确说明，load 前要先拿到模型当前的 `state_dict()`，因为 DCP 需要这个预分配 storage 和当前 sharding 信息来支持 resharding。[DCP recipe](https://docs.pytorch.org/tutorials/recipes/distributed_checkpoint_recipe.html)

4. `各 rank 读取本地需要的数据块`
   这一步才是真正的 IO。
   每个 rank 不会把整个 checkpoint 全读下来，而是尽量只读自己需要的 shard。官方 docs 也是这么描述的：当 load `ShardedTensor` / `DTensor` 时，每个 rank 只读取本地 shard 所需数据。[DCP docs](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html)

5. `重分片 / 重映射`
   如果保存和恢复时并行形态相同，这一步很轻。
   如果 world size 变了，这一步就最难。

例子：

- 保存时 `world_size=8`，每个参数张量切成 8 片
- 恢复时 `world_size=16`，同一个张量现在要切成 16 片

那当前 rank 拿到的数据，可能要从多个旧 shard 里拼出来，再重新切成当前 shard 形态。

这就是为什么分布式恢复的难点是“映射”，不是“开文件”。

6. `恢复模型状态`
   这里恢复的是模型参数。
   如果你用的是 `Stateful` 包装，比如官方 tutorial 里的 `AppState`，那么在 save 时 DCP 会调用对象的 `state_dict()`；在 load 时会先得到这个对象当前的 state dict 形状，再在反序列化完成后调用 `load_state_dict()` 把数据灌回去。[DCP docs](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html) [DCP recipe](https://docs.pytorch.org/tutorials/recipes/distributed_checkpoint_recipe.html)

7. `恢复优化器状态`
   这是比模型参数更容易出错的部分。
   恢复的是：

- Adam 的一阶矩
- Adam 的二阶矩
- step count
- 可能还有 master weights

FSDP 官方文档专门区分了 full/sharded optimizer state dict，并提供了 `full_optim_state_dict()`、`sharded_optim_state_dict()`、`shard_full_optim_state_dict()`、`scatter_full_optim_state_dict()` 等 API，说明优化器状态恢复不是普通单机 `optimizer.load_state_dict()` 那么简单。[FSDP docs](https://docs.pytorch.org/docs/stable/fsdp)

8. `恢复运行时状态`
   这一层常被忽略，但它决定“能不能接着训”。
   常见要恢复的有：

- `global_step`
- `epoch`
- `lr scheduler state`
- `GradScaler state`
- `RNG state`
- `sampler / dataloader progress`

这里很多东西通常不是 DCP 自动懂你的业务，而是你自己在 `AppState.state_dict()` 里明确放进去，再在 `load_state_dict()` 时写回去。

9. `一致性检查`
   这一步不是可有可无。
   DCP 官方文档明确提醒：各 rank 提供给 `load()` 的 key 必须一致，不一致可能直接 hang 或报错。[DCP docs](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html)

工程上常检查：

- 所有 rank 的 key 集是否一致
- 是否有 missing/unexpected keys
- `global_step` 是否一致
- 恢复后第一个 step 的 loss 是否大致接得上
- optimizer/scheduler 是否在正确步数上

**这些状态是什么时候“存进去”的**

checkpoint 不是平时一直偷偷落库，它通常只在你**触发 save 的那个时刻**，把“当前训练状态”打一个快照。

你可以这样理解每一类状态的来源。

- `模型参数`
  来源：此刻模型对象里的参数值。
  什么时候形成：每次 `optimizer.step()` 都会更新。
  一般什么时候保存：通常在一个完整训练 step 结束后保存，最常见是 `optimizer.step()` 之后。

- `优化器状态`
  来源：optimizer 内部 state，比如 Adam 的 `m/v`。
  什么时候形成：第一次更新后开始有意义，之后每步持续演化。
  一般什么时候保存：跟模型参数一起，在 step 边界保存。

- `lr scheduler`
  来源：scheduler 当前内部计数与当前 lr。
  什么时候形成：每次 `scheduler.step()` 更新。
  一般什么时候保存：与 optimizer 配套，放在同一个 checkpoint 里。

- `GradScaler`
  来源：AMP 的动态缩放状态。
  什么时候形成：混精训练过程中不断变化。
  一般什么时候保存：和 optimizer 同步保存。

- `RNG state`
  来源：CPU/GPU 当前随机数生成器状态。
  什么时候形成：训练过程中每次 dropout、随机采样都会推进。
  一般什么时候保存：在 save 触发那一刻抓取。

- `sampler / dataloader progress`
  来源：你当前数据读到哪里了。
  什么时候形成：每次取 batch 都在推进。
  一般什么时候保存：save 触发时一起写入。

- `global_step / epoch`
  来源：训练循环计数器。
  什么时候形成：每完成一个 step/epoch 就推进。
  一般什么时候保存：save 触发时一起写入。

一句话概括：  
**checkpoint 保存的是“触发那一刻的训练现场快照”。**

**一个更直观的训练时序图**

最常见的同步保存时机大概是这样：

```text
Step t:
forward
-> backward
-> optimizer.step()
-> scheduler.step()   (如果你这么设计)
-> 更新 global_step
-> 触发 checkpoint.save()
-> 进入 Step t+1
```

为什么通常喜欢放在 step 边界？
因为这个时刻语义最完整：

- 参数已经更新完
- optimizer state 已经和参数对齐
- 当前 step 已经“结账”
- 恢复时最容易说清楚“从哪一步继续”

不太推荐在半个 backward 中间随便存，因为：

- 梯度可能只算了一部分
- 参数和 optimizer 状态可能处于中间态
- 恢复语义更难定义

**如果用 DCP 的异步保存，时序会更讲究**

PyTorch 官方 async DCP 文档给的逻辑很关键：

- `async_save()` 先把 state staged 到 CPU 内存，默认是 CPU staging
- 然后再异步写磁盘
- 如果用 `DefaultStager`，连 state dict 创建和 GPU->CPU 拷贝也能放到后台线程
- 官方建议大多数场景一次只保留一个异步 checkpoint 请求，避免额外内存压力
- 官方示例还特别强调：必须在下一次 `optimizer.step()` 改参数前，等前一个 checkpoint 的 staging 完成，否则你正在保存的那份参数可能被下一步更新改坏了。[Async DCP recipe](https://docs.pytorch.org/tutorials/recipes/distributed_async_checkpoint_recipe.html) [DCP docs](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html)

把这个流程翻成人话是：

```text
Step t:
forward
-> backward
-> 等上一个 checkpoint 的 staging 完成
-> optimizer.step()
-> 如果还没写完上一个 checkpoint，先等它 upload 完，避免堆积多个请求
-> 触发当前 step 的 async_save
-> Step t+1 的 forward/backward 与这次 checkpoint 的后台落盘并行
```

如果用了更完整的异步 staging，官方给的时间线是：

- 普通 `async_save`：`GPU 计算 -> CPU 拷贝(阻塞) -> 磁盘写(异步)`
- 带 `DefaultStager`：`GPU 计算 || CPU 拷贝(异步) -> 磁盘写(异步)`  
  也就是把更多保存开销挪出主训练路径。[Async DCP recipe](https://docs.pytorch.org/tutorials/recipes/distributed_async_checkpoint_recipe.html)

**checkpoint 的“落库时间策略”怎么设计**

这里“落库”你可以理解成落到本地文件系统、共享文件系统，或者对象存储。策略不是唯一的，但常见上有这几类。

1. `每 N 个 step 保存一次`
   最常见。
   适合大规模训练，因为训练 loop 的基本单位就是 step。
   优点是简单、可预测。
   缺点是如果 step 很慢，恢复粒度会比较粗。

2. `每 M 分钟保存一次`
   更贴近容灾目标。
   比如希望最多损失 10 分钟训练进度，就每 10 分钟保存一次。
   适合长作业和生产训练。

3. `每个 epoch 保存一次`
   适合相对小规模训练或传统 CV/NLP 任务。
   但对超大模型训练通常太粗，因为一个 epoch 可能很久。

4. `按指标保存 best checkpoint`
   这个更多是为了“拿最优模型”，不是为了断点续训。
   常和周期性容灾 checkpoint 分开。

5. `混合策略`
   生产里很常见。
   比如：

- 每 1000 step 异步保存一个 rolling checkpoint
- 每天额外保留一个长期 checkpoint
- 验证集刷新最好指标时再单独存一个 best checkpoint

**怎么选保存频率，本质是一个成本平衡**

保存太勤：

- IO 压力大
- CPU staging / pinned memory 压力大
- 对训练吞吐有影响

保存太稀：

- 一旦失败，回退太多
- 白跑很多 step

所以 checkpoint 间隔本质上是在平衡：

- `checkpoint 成本`
- `故障恢复损失`

一个很实用的经验法则是：
**让 checkpoint 开销占总训练时间的比例足够小，同时把可接受的数据丢失窗口控制在业务能接受的范围内。**

举例：

- 如果一次同步 checkpoint 要 40 秒
- 你能接受 checkpoint 带来 2% 的额外开销
- 那大致应该每 `40 / 0.02 = 2000` 秒左右保存一次

如果用了异步保存，这个比例可以放得更积极一些，因为一部分代价已经从训练主路径挪走了。但异步不是免费，它会多吃 CPU 内存和后台资源。[Async DCP recipe](https://docs.pytorch.org/tutorials/recipes/distributed_async_checkpoint_recipe.html)

**最后给你一个最容易记的版本**

分布式 checkpoint 的恢复可以浓缩成三句话：

- `save` 时：在某个 step 边界，把模型、优化器和运行时状态做成一个分布式快照。
- `load` 时：先按当前 world size 和 FSDP 形态建好空对象，再根据 checkpoint 元数据把旧 shard 映射到当前 shard。
- 难点不在读文件，而在让“旧训练状态”在“当前并行世界”里重新获得正确语义。

参考：

- [PyTorch Distributed Checkpoint 文档](https://docs.pytorch.org/docs/stable/distributed.checkpoint.html)
- [PyTorch DCP 入门教程](https://docs.pytorch.org/tutorials/recipes/distributed_checkpoint_recipe.html)
- [PyTorch DCP 异步保存教程](https://docs.pytorch.org/tutorials/recipes/distributed_async_checkpoint_recipe.html)
- [PyTorch FSDP 文档](https://docs.pytorch.org/docs/stable/fsdp)

如果你要，我下一条可以继续给你补第二张图：**“8 卡保存 -> 16 卡恢复”的重分片示意图**，那个会把“旧 shard 怎么拆给新 rank”画出来。
