```mermaid
flowchart LR
    subgraph P["生产中心（保持现状）"]
        P1["接入层\nNginx / LB / Ingress"]
        P2["苍穹业务应用\nweb / mc / mservice / fileserver"]
        P3["苍穹 gPaaS 平台服务\nkomp / kcs / kme / eye"]
        P4["数据库与数据中间件\nMySQL / PostgreSQL / Redis / Kafka / RabbitMQ / ZooKeeper / ES"]
        P5["现有基础设施\n主机 / 网络 / 存储"]
        P1 --> P2
        P2 --> P3
        P3 --> P4
        P4 --> P5
    end

    subgraph D["灾备中心（基于中立云）"]
        D1["接入层切换目标\nLB / VIP / DNS / Ingress"]
        D2["苍穹业务应用\n继续容器化部署"]
        D3["苍穹 gPaaS 平台服务\n继续容器化部署"]
        D4["数据库与数据中间件\n纳入同步与切换"]
        D5["中立云基础设施\nK8s / 镜像服务 / 云主机 / 网络 / 存储"]
        D1 --> D2
        D2 --> D3
        D3 --> D4
        D4 --> D5
    end

    C["统一切流平台\n同步监控 / 切灾编排 / 回切控制 / 演练 / 健康检查 / 审计"]:::core

    P1 -.入口切换.-> D1
    P2 -.应用接管.-> D2
    P3 -.平台接管.-> D3
    P4 -.数据同步/主备切换.-> D4
    C --- D1
    C --- D2
    C --- D3
    C --- D4

    B1["边界1\n微服务中间件继续沿用金蝶现有体系"]:::boundary
    B2["边界2\n共享文件存储依赖现有厂商能力"]:::boundary
    B3["边界3\n监控/日志恢复不在本期切流范围"]:::boundary
    B4["边界4\n不支持部分切流，按站点级整体切换"]:::boundary
    D3 -.不替换.-> B1
    D5 -.外部依赖.-> B2
    C -.范围外.-> B3
    C -.设计约束.-> B4

    classDef core fill:#0b84f3,color:#fff,stroke:#0b84f3;
    classDef boundary fill:#fff3cd,color:#7a4b00,stroke:#d9a400;

```
