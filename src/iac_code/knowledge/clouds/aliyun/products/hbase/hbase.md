# 云数据库 HBase 产品指引

云数据库 HBase（ApsaraDB for HBase）是面向大数据领域的一站式 NoSQL 数据库，兼容标准 HBase 访问协议，适合 GB 至 PB 级海量半结构化/非结构化数据的存储、检索与分析；典型负载包括风控、推荐、广告、物联网、车联网、Feeds 流、数据大屏、日志与轨迹。ROS 模板用于声明和配置集群资源，不应把创建资源写成只读查询。

## 资源选型与导航

| 目标 | ROS 类型 | 选择依据与关键依赖 |
| --- | --- | --- |
| 新建单可用区 HBase 集群，或管理存量单可用区集群 | `ALIYUN::HBase::Cluster` | 未要求主/备/仲裁三可用区容灾时采用。新建时必填 `CoreInstanceType`、`Engine`、`EngineVersion`、`NodeCount`、`PayType`、`ZoneId`；`VpcId` 与 `VSwitchId` 可复用已有网络或同栈创建，两者均留空表示经典网络。字段、部署模式与网络依赖见 [HBase 集群选型与部署依赖](knowledge://clouds/aliyun/products/hbase/resource-selection-and-dependencies.md)；存量变更见 [HBase 配置变更与迁移决策](knowledge://clouds/aliyun/products/hbase/config-change-migration.md)。 |
| 新建主、备、仲裁三可用区 HBase 增强版集群 | `ALIYUN::HBase::MultiZoneCluster` | 显式要求三可用区容灾时采用，不要用多个单可用区 `Cluster` 拼装。仅支持 `Engine=hbaseue`，`EngineVersion` 与 `ArchVersion` 均为 `2.0`；三组 `*ZoneId`/`*VSwitchId` 与 `MultiZoneCombination` 必填，交换机必须位于对应可用区。字段差异见 [HBase 集群选型与部署依赖](knowledge://clouds/aliyun/products/hbase/resource-selection-and-dependencies.md)。 |

- 规格库存、可用区组合和权限不能由离线模板证明：`CoreInstanceType`、`MasterInstanceType` 用 `DescribeAvailableResource` 查询，`LogInstanceType` 用 `DescribeInstanceType` 查询，多可用区组合用购买页或 `DescribeMultiZoneAvailableRegions` 查询。
- 输出集群 ID 时用 `Fn::GetAtt` 读取已声明资源的 `ClusterId`，不能用资源名或参数代替实际返回属性。

## 关键操作判断

- 新建集群：先按上表选型，再在 [HBase 集群选型与部署依赖](knowledge://clouds/aliyun/products/hbase/resource-selection-and-dependencies.md) 核对引擎/版本、节点、磁盘、网络、计费与输出，不主动补齐用户未要求的可选属性。
- 修改存量单可用区 `ALIYUN::HBase::Cluster`：先按官方资源文档逐属性“允许更新”标记判定。`NodeCount` 与 `MasterInstanceType` 可在原资源上更新；`EngineVersion`、`ZoneId`、`DiskType`、`PayType`、`VpcId`/`VSwitchId`、`EncryptionKey`、`ColdStorageSize`、`Period` 等不可更新，应新建目标集群并规划数据迁移与连接切换。该判定不套用 `ALIYUN::HBase::MultiZoneCluster`。逐项判定、混合变更、迁移路径和既有资源保护见 [HBase 配置变更与迁移决策](knowledge://clouds/aliyun/products/hbase/config-change-migration.md)。

## 官方资料

- 产品概述：https://help.aliyun.com/zh/hbase/product-overview/what-is-apsaradb-for-hbase
- `ALIYUN::HBase::Cluster` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster
- `ALIYUN::HBase::MultiZoneCluster` 资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster
