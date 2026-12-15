# 创建多可用区 HBase 增强版集群

适用于使用 `ALIYUN::HBase::MultiZoneCluster` 创建主、备、仲裁三可用区 HBase 增强版集群的场景（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)）。

## 何时采用

- 需要同城三可用区容灾，并且明确采用主可用区、备可用区与仲裁可用区共同部署的架构。
- 仅适用于 HBase 增强版：`Engine` 固定为 `hbaseue`，`EngineVersion` 与 `ArchVersion` 均固定为 `2.0`；需要 `hbase` 或 `bds` 时改用[创建单可用区 HBase 集群](knowledge://clouds/aliyun/products/hbase/create-single-zone-cluster.md)。
- 适合需要分别规划 Core 与 Log 节点规格、数量和磁盘容量的场景。

## 前置依赖与网络选择

- 必填输入按业务分组：引擎与架构为 `Engine`、`EngineVersion`、`ArchVersion`；可用区与网络为 `MultiZoneCombination`、`PrimaryZoneId`/`PrimaryVSwitchId`、`StandbyZoneId`/`StandbyVSwitchId`、`ArbiterZoneId`/`ArbiterVSwitchId`；核心节点为 `CoreInstanceType`、`CoreNodeCount`、`CoreDiskType`、`CoreDiskSize`；日志节点为 `LogInstanceType`、`LogNodeCount`、`LogDiskType`、`LogDiskSize`；计费为 `PayType`。
- 三组交换机全部必填，且每组交换机必须位于对应可用区；`MultiZoneCombination` 必须与三个可用区的整体组合匹配。网络取舍见[规划 HBase 网络与访问控制](knowledge://clouds/aliyun/products/hbase/plan-network-and-access.md)。
- `VpcId` 可选，但不能替代三个交换机字段；若填写，应与目标地域和三组交换机的网络归属一致。不要把单可用区资源“`VpcId` 与 `VSwitchId` 均留空使用经典网络”的条件推广到本资源。
- 复用已有交换机时，先确认三个目标可用区均有满足组合的交换机，再以调用方输入传入 ID。同栈创建时，分别声明所需网络资源并引用其 ID；网络资源类型与属性以 ROS 官方资源目录为准。

## 配置决策

- 容量与节点规模先按约束规划：`CoreNodeCount` 为 2–20 且是 2 的倍数；`LogNodeCount` 为 4–400 且是 4 的倍数；`CoreDiskSize` 与 `LogDiskSize` 均为 400–64000 GB，步长 40 GB。
- `CoreDiskType` 与 `LogDiskType` 允许 `cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`，不含 `cloud_essd_pl1`。
- 实例规格、日志节点规格与可用区组合的查询入口见[查询可用规格与补齐约束证据](knowledge://clouds/aliyun/products/hbase/query-available-specs-and-constraints.md)。
- 计费、购买时长、自动续费、命名、释放保护与资源组见[配置 HBase 计费与生命周期](knowledge://clouds/aliyun/products/hbase/configure-billing-and-lifecycle.md)。

## 容易踩的坑

- 套用单可用区字段：本资源没有 `ZoneId`、`NodeCount`、`VSwitchId`、`DiskSize`、`DiskType`、`ColdStorageSize`、`EncryptionKey`；节点与磁盘分别使用 Core/Log 字段，网络使用三组配对字段。
- 引擎与版本越界：`Engine` 只能为 `hbaseue`，`EngineVersion` 与 `ArchVersion` 只能为 `2.0`，不能沿用单可用区三引擎选择。
- 磁盘类型越界：`cloud_essd_pl1` 不在 `CoreDiskType`/`LogDiskType` 允许列表中。
- 节点数或磁盘容量不满足倍数/步长；容量规划应预留满足约束的余量。
- 交换机与可用区不配对，或 `MultiZoneCombination` 不是地域支持的组合；这些运行时事实无法仅凭离线模板确认。

## 官方依据

- [`ALIYUN::HBase::MultiZoneCluster` ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)
- [什么是云数据库HBase](https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase)
