# Kubernetes 原生 AI 编排学习清单

## 1. 这份清单怎么用

这份清单对应路线图里的 `3.5 第五层：Kubernetes 原生 AI 编排`。

它默认你已经完成四件事：

- 已经具备 `模型工作负载语义` 的基本直觉
- 已经理解 `单机 GPU 节点` 的拓扑、显存和设备暴露方式
- 已经能用训练运行时视角理解 `DP / TP / PP / EP / checkpoint / 通信`
- 已经建立 `推理运行时与服务数据面` 的边界感

如果前四层没打牢，这一层会很容易学成“会装几个控制器”：

- 知道 `Kueue / Volcano / LWS / DRA / CDI`
- 但不知道它们分别在解决 `准入 / 排队 / 资源抽象 / 放置 / 生命周期 / 运行时对接` 的哪一段
- 更不知道为什么 AI 编排不能只看 `Pod -> Node`，而必须看 `Workload -> Admission -> Claim -> Placement -> Runtime`

这份清单的目标不是让你立刻搭一个完美 AI 调度平台，而是让你先建立 Kubernetes 原生 AI 编排最关键的判断力：

- 看到一个 AI workload 时，先判断它更像：
  - `batch job`
  - `distributed training`
  - `long-running serving`
  - `multi-host inference`
  - `需要 gang / topology / claim 的混合工作负载`
- 看到一个编排诉求时，能区分优先改：
  - `admission`
  - `queue / quota / cohort`
  - `gang scheduling`
  - `topology aware placement`
  - `device abstraction`
  - `runtime integration`
- 看到一个资源问题时，能区分它更像：
  - `设备发现问题`
  - `资源声明问题`
  - `准入问题`
  - `放置问题`
  - `工作负载语义没有进调度系统`

这一层必须达到的标准非常明确：

- 不再只从 `Pod -> Node` 看调度，而是从 `Workload -> Admission -> Claim -> Placement -> Runtime`
- 能设计 AI 作业和 AI 推理实例的统一资源模型
- 能把资源管理从“设备枚举”升级成“工作负载感知”

建议节奏：

- 按 `3 周` 推进，不要和新的 runtime 主题并行发散
- 每天只追一个核心问题，不同时啃 `Kueue`、`Volcano`、`LWS`、`DRA`
- 每天必须有输出，不允许只看 CRD 和 YAML 不沉淀
- 每天只问一个问题：
  - `这个知识点会如何改变我对 AI 工作负载编排、准入和资源模型的判断`

配套阅读：

- [AI-Infra架构师冲顶路线图](./AI-Infra架构师冲顶路线图.md)
- [第一层模型工作负载语义学习清单](./第一层模型工作负载语义学习清单.md)
- [分布式训练运行时学习清单](./分布式训练运行时学习清单.md)
- [推理运行时与服务数据面学习清单](./推理运行时与服务数据面学习清单.md)

---

## 2. 三周执行计划

## 第 1 周：建立 Workload -> Admission -> Placement 主线

这一周的目标，不是立刻配一堆调度器，而是先把 Kubernetes 原生 AI 编排的最小主线走通：

`Workload 是什么 -> 谁决定能不能进场 -> 谁给它留资源 -> 谁决定它放哪`

### Day 1：为什么 AI 编排不是普通 Pod 调度

看什么：

- [Kueue Overview](https://kueue.sigs.k8s.io/docs/overview/)
- [Kueue Concepts](https://kueue.sigs.k8s.io/docs/concepts/)

看完要会什么：

- 理解 AI workload 编排的起点不是 `Pod scheduling`，而是 `Workload admission`
- 理解 `queueing`、`quota reservation`、`admission` 和 `pod scheduling` 不是一回事
- 理解为什么训练作业和推理服务都不能只靠 default scheduler 的逐 Pod 放置逻辑

当天输出：

- 画一张图：
  - `Workload -> Queue -> Admission -> Pod Scheduling -> Runtime` 的路径图

自检问题：

- 为什么 AI workload 的第一性问题常常不是“这个 Pod 放哪”，而是“这个 Workload 什么时候允许开始”

### Day 2：Queue、ClusterQueue、Cohort、Fair Sharing 与 Preemption

看什么：

- [Cluster Queue](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/)
- [Cohort](https://kueue.sigs.k8s.io/docs/concepts/cohort/)
- [Fair Sharing](https://kueue.sigs.k8s.io/docs/concepts/fair_sharing/)
- [Preemption](https://kueue.sigs.k8s.io/docs/concepts/preemption/)

看完要会什么：

- 理解 `LocalQueue / ClusterQueue / Cohort` 的分层含义
- 理解为什么 AI 平台不能只靠 namespace quota，而要引入队列和共享配额池
- 理解 `fair sharing` 和 `preemption` 在 GPU 紧缺时如何共同决定谁先跑

当天输出：

- 列一张表：
  - `namespace quota / ClusterQueue / Cohort / Fair Sharing / Preemption` 分别更适合解决什么问题

自检问题：

- 为什么多个团队抢 GPU 时，仅靠 namespace 配额和默认调度很容易失控

### Day 3：LeaderWorkerSet、Gang Scheduling 与组级语义

看什么：

- [LeaderWorkerSet Overview](https://lws.sigs.k8s.io/docs/overview/)
- [Run LeaderWorkerSet with Kueue](https://kueue.sigs.k8s.io/docs/tasks/run/leaderworkerset/)
- [Volcano PodGroup](https://volcano.sh/en/docs/podgroup/)

看完要会什么：

- 理解 `LeaderWorkerSet` 为什么不是普通 Deployment
- 理解 `gang scheduling` 为什么对分布式训练和多机推理是刚需
- 理解为什么 AI workload 经常需要 `all-or-nothing` 的组级准入与放置语义

当天输出：

- 画一张图：
  - `LWS replica = leader + workers` 与 `PodGroup / gang` 的关系图

自检问题：

- 为什么一个 8 卡作业只先调上 5 个 Pod，往往比“整组等待”更糟

### Day 4：Topology Aware Scheduling 与“调得上”和“调得好”的差别

看什么：

- [Topology Aware Scheduling](https://kueue.sigs.k8s.io/docs/concepts/topology_aware_scheduling/)
- [Kueue Concepts](https://kueue.sigs.k8s.io/docs/concepts/)

看完要会什么：

- 理解拓扑感知调度不只是“找空节点”，而是“找通信代价更合适的节点组”
- 理解 `rack / block / node labels / topology domain` 对训练和多机推理的意义
- 理解为什么 AI workload 需要从“可运行”升级到“可高效运行”

当天输出：

- 写一段说明：
  - `为什么 AI 编排不能只追求能调上，还要追求调得近、调得稳`

自检问题：

- 为什么同样都是 8 张 GPU，“分散在很多机架”和“落在同一拓扑域”对训练和多机推理差别很大

### Day 5：阶段复盘

做什么：

- 回头把 Day 1-4 串起来
- 形成一个 `Workload -> Queue -> Admission -> Group -> Placement` 的主线图

当天输出：

- 一页总结：
  - `为什么 Kubernetes 原生 AI 编排的起点是 Workload，而不是 Pod`

自检问题：

- 如果一个 AI 作业总是排不上或调不稳，你会先看 queue、gang 还是 topology

```mermaid
flowchart LR
    A["用户提交 AI Workload"] --> B["进入 Queue / ClusterQueue"]
    B --> C["Quota Reservation"]
    C --> D["Admission / Fair Sharing / Preemption"]
    D --> E["Group Ready"]
    E --> F["Topology-aware Placement"]
    F --> G["Pods Created"]
    G --> H["Runtime Starts"]
```

---

## 第 2 周：建立 DRA、CDI 与统一资源模型直觉

这一周的目标，是把问题从“怎么排队和放置”推进到“资源到底怎么被声明、分配和注入”。

### Day 6：从 Device Plugin 到 CDI，再到 DRA

看什么：

- [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)
- [Container Device Interface Support in the GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/cdi.html)

看完要会什么：

- 理解 `Device Plugin -> CDI -> DRA` 是资源抽象逐步升级的路径
- 理解为什么 `CDI` 更像统一设备注入协议，而 `DRA` 更像声明式设备分配框架
- 理解“设备枚举”为什么不够支撑未来 AI workload

当天输出：

- 列一张表：
  - `Device Plugin / CDI / DRA` 分别解决什么问题

自检问题：

- 为什么 GPU 调度未来不应该只停留在“node 上有几张卡”的层面

### Day 7：DRA 的核心对象与 Claim 语义

看什么：

- [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)
- [Allocate Devices with DRA](https://kubernetes.io/docs/tasks/configure-pod-container/assign-resources/allocate-devices-dra/)

看完要会什么：

- 理解 `DeviceClass`、`ResourceClaim`、`ResourceClaimTemplate`、`ResourceSlice` 的角色
- 理解 claim 不是“请求一个数字”，而是“请求一种满足条件的设备实例”
- 理解 DRA 怎样把“设备存在”变成“工作负载可消费”

当天输出：

- 画一张图：
  - `DeviceClass -> ResourceClaim -> ResourceSlice -> Allocation -> Pod` 的关系图

自检问题：

- 为什么 DRA 的关键不是换了几个 CRD，而是把资源分配从“计数型”变成“声明型”

### Day 8：Admission 与 Claim 怎么连起来

看什么：

- [Admission Check](https://kueue.sigs.k8s.io/docs/concepts/admission_check/)
- [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)

看完要会什么：

- 理解 `admission` 管的是 workload 什么时候被允许开始
- 理解 `claim` 管的是 workload 实际要消耗哪类设备与哪份资源
- 理解为什么 `准入` 和 `分配` 是两段不同但必须连起来的流程

当天输出：

- 写一段说明：
  - `为什么 AI workload 的 admission 和 claim 不能混成一个步骤理解`

自检问题：

- 为什么“我同意你开始跑”不等于“我已经把你要的 GPU / NIC / 拓扑域都分配好了”

### Day 9：Quota、Queue、Cohort、Claim、Placement 如何形成统一资源模型

看什么：

- [Cluster Queue](https://kueue.sigs.k8s.io/docs/concepts/cluster_queue/)
- [Cohort](https://kueue.sigs.k8s.io/docs/concepts/cohort/)
- [Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/)

看完要会什么：

- 理解平台级 quota 和 claim 级资源选择是两层不同的资源管理
- 理解 `queue / cohort` 解决的是“谁有资格用资源”，`DRA` 解决的是“具体分哪份资源”
- 理解统一资源模型为什么必须兼顾逻辑配额和物理设备

当天输出：

- 列一张表：
  - `Quota / Queue / Cohort / Claim / Placement` 各自在统一资源模型里扮演什么角色

自检问题：

- 为什么只做 quota 管理不够，只做 device allocation 也不够

### Day 10：阶段复盘

做什么：

- 回头把 Day 6-9 串起来
- 形成一个 `Admission -> Claim -> Placement -> CDI injection` 的资源路径图

当天输出：

- 一页总结：
  - `为什么 DRA + CDI 代表的是资源管理升级，而不是设备接入细节升级`

自检问题：

- 你能不能解释为什么未来 AI 平台的核心不再是“枚举 GPU”，而是“按 workload 语义分配设备”

---

## 第 3 周：建立 batch 与 serving 的统一编排方法论

这一周的目标，是把前面学到的 admission、gang、topology、claim 机制，翻译成平台设计语言。

### Day 11：batch workload 与 long-running serving workload 的统一与差异

看什么：

- 回看前 2 周笔记
- 配合 [Kueue Concepts](https://kueue.sigs.k8s.io/docs/concepts/)
- 配合 [LeaderWorkerSet Overview](https://lws.sigs.k8s.io/docs/overview/)

看完要会什么：

- 理解 batch workload 更关心排队、公平性、完整资源集和作业完成
- 理解 long-running serving workload 更关心热副本、可用容量、会话局部性和渐进导流
- 理解“统一编排”不是用同一套策略，而是用同一套控制面语义管理不同 workload

当天输出：

- 列一张表：
  - `batch workload` 和 `serving workload` 在 admission、placement、scaling、recovery 上的差异

自检问题：

- 为什么 batch 作业适合“等资源齐了再跑”，而在线 serving 更关注“副本热不热、流量怎么切”

### Day 12：Kubernetes 原生 AI 编排 MVP 路线

做什么：

- 假设你现在要做一个 Kubernetes 原生 AI 编排 MVP
- 只允许先选一条最稳的主线

当天输出：

- 写一页方案：
  - `如何从 Queue + Gang + Topology 开始，逐步演进到 DRA + CDI + workload-aware scheduling`

自检问题：

- 为什么 AI 编排平台的 MVP 不是“把所有调度器和驱动都装上”，而是先把 admission、resource model 和 placement 语义定义清楚

---

## 3. 这层学完之后你应该具备什么判断力

如果这份清单吃透，你至少应该具备以下判断力：

- 看到一个 AI workload，不再先问 `Pod 调到哪台机器`，而是先问：
  - `它是什么 Workload`
  - `它需要什么 Admission 语义`
  - `它要声明什么 Claim`
  - `它应该按什么拓扑被放置`
  - `最后由哪个 Runtime 去消费这些资源`
- 看到一个平台诉求，不再只会说 `上 Kueue` 或 `上 Volcano`，而是能明确区分：
  - `准入问题`
  - `排队与配额问题`
  - `组级放置问题`
  - `设备抽象问题`
  - `runtime 集成问题`
- 能设计 AI 作业和 AI 推理实例的统一资源模型，至少能把以下几层串起来：
  - `queue`
  - `cohort`
  - `quota`
  - `claim`
  - `topology`
  - `placement`
  - `runtime`

## 4. 一句话总结

Kubernetes 原生 AI 编排这一层的核心，不是多学几个新控制器，而是把调度视角从 `Pod -> Node` 升级到 `Workload -> Admission -> Claim -> Placement -> Runtime`。只有走到这一步，你才真正开始具备 AI 平台级的编排判断力。
