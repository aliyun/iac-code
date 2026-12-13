# 配置变更与迁移决策（存量单可用区 Cluster）

[返回云数据库 HBase 主入口](knowledge://clouds/aliyun/products/hbase/hbase.md)

## 何时采用

已用 ROS 管理存量 `ALIYUN::HBase::Cluster`，想扩缩 Core 节点、升级 Master 规格，或更换引擎版本、磁盘类型、可用区、网络、付费类型，或开启/调整云盘加密与冷存储时，先按官方“允许更新”标记判断能否在原栈原地更新。不要因为模板语法可写，就假定产品会在原集群上完成变更。新建集群的选型与取值约束见[HBase 集群选型与部署依赖](knowledge://clouds/aliyun/products/hbase/resource-selection-and-dependencies.md)。

## 原地更新判定

官方 `ALIYUN::HBase::Cluster` 文档逐属性给出“允许更新”标记：标记“是”的属性可在原栈修改并更新；标记“否”的属性不可原地更新，应新建目标配置集群并规划数据迁移与应用切换，不要直接修改原模板属性值后当作原地变更提交。

| 想变更的配置 | ROS 属性 | 官方允许更新 | 决策 |
| --- | --- | --- | --- |
| 扩缩 Core 节点 | `NodeCount` | 是 | 原栈修改并更新；仍受当前部署模式节点数约束 |
| 升级 Master 规格 | `MasterInstanceType` | 是 | 原栈修改并更新；先用 `DescribeAvailableResource` 核实可用规格 |
| 更换引擎版本 | `EngineVersion` | 否 | 新建目标版本集群并迁移 |
| 更换可用区 | `ZoneId` | 否 | 新建目标可用区集群并迁移 |
| 更换 Core 磁盘类型 | `DiskType` | 否 | 新建目标磁盘类型集群并迁移，不假定磁盘原地转换 |
| 更换付费类型 | `PayType` | 否 | 不作为 ROS 原地变更；产品侧是否另有计费转换入口未核实，先查官方文档，否则按新建迁移规划 |
| 更换 VPC 或交换机 | `VpcId`、`VSwitchId` | 否 | 新建目标网络中的集群并迁移，规划网络连通与连接切换 |
| 启用或更换云盘加密 | `EncryptionKey` | 否 | 作为初始配置规划；开启后无法关闭，清空属性不等于关闭加密 |
| 开启或调整冷存储 | `ColdStorageSize` | 否 | 作为初始配置规划；仅 `hbaseue` 有效，取值 0 或 800–1000000 |
| 调整包年包月时长 | `Period` | 否 | 不作为 ROS 原地更新；续费/计费变化先核对官方操作，必要时新建迁移 |
| 自动续费周期 | `AutoRenewPeriod` | 否 | 不作为 ROS 原地更新；按官方续费操作或新资源配置处理 |
| 资源组归属 | `ResourceGroupId` | 否 | 不作为 ROS 原地更新；按官方资源组操作或新资源配置处理 |

上表列出官方资源文档中已核对的常见变更项。未给出更新标记的属性（如 `ClusterName`、`CoreInstanceType`、`Engine`、`DiskSize`、`SecurityIPList`、`PeriodUnit`、`DeletionProtection`）操作前逐项查官方资源文档，不得默认可原地更新，也不得把本表外推为全属性清单。`ALIYUN::HBase::MultiZoneCluster` 的更新标记未在摘录中给出，不套用本页结论。

## 约束对变更方案的限制

- `NodeCount`：单节点实例固定 1，无法通过调大 `NodeCount` 为单节点实例扩容；云盘版 2–100、本地盘 4–100，扩缩不得越界。
- `EncryptionKey`：当前云盘版加密开启后无法关闭，属于创建时的一次性决策；存量未加密集群要开启、或加密集群要去掉加密，都按新建加迁移规划。
- `ColdStorageSize`：仅 `hbaseue` 引擎有效，取值 0 或 800–1000000；非 `hbaseue` 不应把开启冷存储当作可用能力。
- `EngineVersion`：目标新集群的引擎与版本仍须匹配（`hbase`→`1.1`/`2.0`、`hbaseue`→`2.0`、`bds`→`1.0`）。
- 混合变更：同一目标同时包含“允许更新”和“不允许更新”属性时，以不可更新项为准走新建迁移；目标集群一次性带上目标 `NodeCount` 与 `MasterInstanceType`，不要只提交可更新部分而让实际配置停在中间状态。
- 多个不可更新项同时变更时，按一个目标集群整体规划，避免把原资源改成不存在或不可回退的中间状态。

## 既有资源保护与迁移路径

1. 判定：按官方“允许更新”标记逐属性核对；仅修改标记“是”的属性，保持资源逻辑 ID 与其余属性定义不变。
2. 新建：保持原资源定义与逻辑 ID 不动，以新逻辑 ID 新增目标配置的 `Cluster`，或用独立栈管理新集群；目标配置先按选型与部署依赖专题核对全部约束。
3. 迁移：数据迁移工具、兼容性、停写窗口与具体步骤以云数据库 HBase 官方操作文档为准，本页不虚构。新集群连接地址以新资源自身的 `ServiceConnAddrs`、`SlbConnAddrs`、`ZkConnAddrs` 等输出为准，不要沿用原集群输出；应用侧、模板输出与依赖资源需在验证后切换。
4. 保护：数据迁移与应用切换验证完成前，不删除、不释放原集群；可用 `DeletionProtection`（默认 `false`）降低误释放风险，但它不是备份或迁移方案。新旧集群并存时分别核对网络、白名单与连接地址，不把旧集群引用直接套到新集群。
5. 收尾：新集群数据与读写验证通过后，再按明确决策从模板移除旧资源并释放原集群。若官方运营能力提供某项配置的非 ROS 修改路径，先核对该操作与模板属性的一致性，不要把它误写成 ROS 可原地更新。

## 易错边界

- 把 `EngineVersion`、`DiskType`、`EncryptionKey` 等标记“否”的属性当作可原地修改直接提交：该路径不可达，正确做法是新建集群并迁移。
- 单节点实例想通过调大 `NodeCount` 扩容：单节点固定 1，须按目标部署模式重建。
- 非 `hbaseue` 引擎开启冷存储：无效。
- 加密开启后想通过清空 `EncryptionKey` 关闭：无法关闭，只能按业务需求新建集群。
- 迁移未完成前删除或释放原集群：造成服务与数据风险；应新增并存、验证后收尾。
- 把 `Cluster` 的更新判定套用到 `MultiZoneCluster`：字段与部署约束不同，需单独查官方资源文档。

## 官方资料

- `ALIYUN::HBase::Cluster` 资源文档（含逐属性“允许更新”标记）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster
- 云数据库 HBase 官方文档入口：https://help.aliyun.com/zh/hbase/
- 选型与字段约束：[HBase 集群选型与部署依赖](knowledge://clouds/aliyun/products/hbase/resource-selection-and-dependencies.md)
