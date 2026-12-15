# 创建单可用区 HBase 集群

适用于使用 `ALIYUN::HBase::Cluster` 创建单可用区 HBase 集群的场景（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)）。

## 何时采用

- 业务没有明确主/备/仲裁跨可用区容灾要求，单可用区即可满足成本、时延与容量目标。
- 引擎可按需选择标准版 `hbase`、增强版 `hbaseue` 或 `bds`；需要同城三可用区部署时改用[创建多可用区 HBase 增强版集群](knowledge://clouds/aliyun/products/hbase/create-multi-zone-cluster.md)。
- 适合 GB 至 PB 级吞吐、检索与分析类 NoSQL 负载（[什么是云数据库HBase](https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase)）。

## 前置依赖与网络选择

- 必填基础输入包括 `ZoneId`、`CoreInstanceType`、`Engine`、`EngineVersion`、`NodeCount`、`PayType`。`ZoneId` 是目标可用区；实例规格可用性属运行时事实。
- `VpcId` 与 `VSwitchId` 可选。官方描述称两者均留空时使用经典网络；选择 VPC 时应提供对应可用区的交换机，并保证 `ZoneId` 与交换机所在可用区一致。网络取舍见[规划 HBase 网络与访问控制](knowledge://clouds/aliyun/products/hbase/plan-network-and-access.md)。
- 复用已有网络或同栈创建网络不改变本资源约束；复用时调用方提供 VPC/交换机 ID，同栈创建时引用模板内声明的网络资源结果。具体网络资源类型与属性以 ROS 官方资源目录为准。

## 配置决策

- 引擎与版本必须匹配：`hbase` 常见组合为 `1.1` 或 `2.0`，`hbaseue` 为 `2.0`，`bds` 为 `1.0`；生成前按目标引擎核对 `EngineVersion`。
- `NodeCount` 为核心节点数。官方摘录只说明单节点实例存在固定节点数，具体数值与非单节点完整范围不完整；落地前查 [Cluster schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)。
- `DiskType` 允许 `cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`、`cloud_essd_pl1`。`DiskSize` 为单节点磁盘容量，官方摘录给出单节点模式 20–500 GB；步长与非单节点范围不完整，不要猜测。
- `ColdStorageSize` 为 0 表示关闭冷存储；启用时自 800 GB 起，上限与适用条件摘录不完整。`EncryptionKey` 未启用云盘加密时为空；官方摘录提示开启后可能无法关闭，启用前核实完整限制。
- `MasterInstanceType` 可选；实例规格查询入口见[查询可用规格与补齐约束证据](knowledge://clouds/aliyun/products/hbase/query-available-specs-and-constraints.md)。
- 计费、购买时长、自动续费、命名、释放保护与资源组见[配置 HBase 计费与生命周期](knowledge://clouds/aliyun/products/hbase/configure-billing-and-lifecycle.md)。

## 容易踩的坑

- 引擎与版本错配，例如给 `bds` 配置 `2.0`；先确认引擎，再选择版本。
- `ZoneId` 与交换机可用区不一致，部署阶段才暴露；创建前核对交换机归属。
- 把官方摘录中的单节点 `NodeCount`、`DiskSize` 范围推广到所有部署模式；未完整给出的范围以 schema 或查询结果为准。
- 跨资源套用字段：本资源没有多可用区的三组网络字段和 Core/Log 分组字段，也不要把多可用区固定为 `hbaseue` 的限制当作单可用区全局限制。

## 官方依据

- [`ALIYUN::HBase::Cluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)
- [什么是云数据库HBase](https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase)
