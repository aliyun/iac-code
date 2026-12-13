# 云数据库 HBase 产品参考

云数据库 HBase（ApsaraDB for HBase）是面向大数据领域的一站式 NoSQL 数据库，适合 GB 到 PB 级吞吐、检索与分析负载，兼容标准 HBase 访问协议，并提供低成本存储、高扩展吞吐与智能数据处理能力（[什么是云数据库HBase](https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase)）。在 ROS 中，`ALIYUN::HBase::Cluster` 用于创建单可用区集群，`ALIYUN::HBase::MultiZoneCluster` 用于创建主、备、仲裁三可用区的 HBase 增强版集群。

## 核心选型

- **单可用区部署**：没有明确主/备/仲裁跨可用区容灾要求时选择 `ALIYUN::HBase::Cluster`。`Engine` 可选 `hbase`、`hbaseue` 或 `bds`，`EngineVersion` 必须与引擎组合匹配。创建决策见[创建单可用区 HBase 集群](knowledge://clouds/aliyun/products/hbase/create-single-zone-cluster.md)。
- **同城三可用区容灾**：需要主、备、仲裁三个可用区时选择 `ALIYUN::HBase::MultiZoneCluster`。该资源仅支持 `hbaseue`，`EngineVersion` 与 `ArchVersion` 均为 `2.0`；Core 与 Log 节点的规格、数量和磁盘分别配置。创建决策见[创建多可用区 HBase 增强版集群](knowledge://clouds/aliyun/products/hbase/create-multi-zone-cluster.md)。
- **网络与访问**：经典网络、VPC、交换机、可用区配对与白名单决策见[规划 HBase 网络与访问控制](knowledge://clouds/aliyun/products/hbase/plan-network-and-access.md)。
- **计费与生命周期**：付费方式、购买时长、自动续费、命名、释放保护与资源组见[配置 HBase 计费与生命周期](knowledge://clouds/aliyun/products/hbase/configure-billing-and-lifecycle.md)。
- **规格与证据补齐**：实例规格、日志节点规格、多可用区组合或截断约束需要运行时确认时，见[查询可用规格与补齐约束证据](knowledge://clouds/aliyun/products/hbase/query-available-specs-and-constraints.md)。

## 关键约束与操作判断

- 两类资源字段集合不互通。`Cluster` 使用 `ZoneId`、`NodeCount`、`DiskSize`/`DiskType` 等单可用区字段；`MultiZoneCluster` 使用三组 `*ZoneId`/`*VSwitchId`、`MultiZoneCombination` 以及 Core/Log 分组字段，跨资源改写前逐字段核对 schema。
- 多可用区容量受节点倍数与磁盘步长约束；单可用区的非单节点节点数、磁盘步长和冷存储上限在官方摘录中不完整，不能猜测补全。
- 复用已有 VPC/交换机适合网络由外部统一管理的场景；同栈创建网络适合网络与集群同生命周期交付。多可用区无论复用还是同栈创建，都必须先满足三组交换机与可用区配对以及 `MultiZoneCombination` 前提。
- 实例规格、地域可用性、可用区组合与库存是运行时事实，离线参考不能证明其可用；需要确认时进入[查询可用规格与补齐约束证据](knowledge://clouds/aliyun/products/hbase/query-available-specs-and-constraints.md)。
- 连接地址类输出为复合结构，引用子字段前先查官方 schema；输出清单与访问判断见[规划 HBase 网络与访问控制](knowledge://clouds/aliyun/products/hbase/plan-network-and-access.md)。

通用 ROS 模板参数与 Metadata 规范见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。字段与枚举的完整定义分别以 [Cluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster) 和 [MultiZoneCluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster) 为准。

## 官方依据

- [云数据库HBase版产品文档](https://help.aliyun.com/zh/hbase/)
- [什么是云数据库HBase](https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase)
- [`ALIYUN::HBase::Cluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)
- [`ALIYUN::HBase::MultiZoneCluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)
