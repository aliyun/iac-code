# 云数据库 HBase 集群选型与部署依赖

返回入口：[云数据库 HBase 产品指引](knowledge://clouds/aliyun/products/hbase/hbase.md)。本专题覆盖 `ALIYUN::HBase::Cluster` 与 `ALIYUN::HBase::MultiZoneCluster` 的资源能力、部署依赖与易错边界；字段以官方 ROS 资源文档和 schema 为准，本文不证明规格库存、权限或运行时可用性。

## 何时采用哪种资源

- `ALIYUN::HBase::Cluster`：创建单可用区 HBase 集群，适用于未要求主/备/仲裁三可用区容灾的场景。引擎可为 `hbase`、`hbaseue` 或 `bds`，版本必须按引擎组合核对：`hbase` 为 `1.1`/`2.0`，`hbaseue` 为 `2.0`，`bds` 为 `1.0`。
- `ALIYUN::HBase::MultiZoneCluster`：创建主、备、仲裁三可用区的 HBase 增强版集群，适用于显式要求多可用区或主/备/仲裁部署的场景。当前仅支持 `hbaseue`，`EngineVersion` 与 `ArchVersion` 均为 `2.0`，不得写入 `hbase` 或 `bds`。

## 字段核对与证据边界

- 查证顺序：先由主入口确定产品与业务目标，再按本页确定单可用区或多可用区资源及依赖；涉及存量变更时再读 [HBase 配置变更与迁移决策](knowledge://clouds/aliyun/products/hbase/config-change-migration.md)。
- 字段名、必填性、枚举、输出结构和“允许更新”标记以对应官方 ROS 资源文档与 schema 为准：[ALIYUN::HBase::Cluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)、[ALIYUN::HBase::MultiZoneCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)；摘录不完整时查官方完整定义，不据摘录推断完整约束。
- 运行时规格、可用区组合与权限不能由模板证明，按各资源分节给出的查询入口核实；不要用另一资源的字段或不完整资料外推。

## 单可用区 Cluster 的能力与边界

字段依据：[ALIYUN::HBase::Cluster 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster)。

`ALIYUN::HBase::Cluster` 的必填直接属性为 `CoreInstanceType`、`Engine`、`EngineVersion`、`NodeCount`、`PayType`、`ZoneId`。常用可选属性按业务条件启用，不主动补齐：

- 节点与磁盘：`CoreInstanceType` 与可选 `MasterInstanceType` 的可用规格先用 `DescribeAvailableResource` 查询。`NodeCount` 表示 Core 节点数：单节点实例固定为 `1`；云盘版为 `2~100`；本地盘为 `4~100`。`DiskType` 可取 `cloud_efficiency`、`cloud_essd_pl1`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`。`DiskSize` 为节点磁盘容量，单节点模式常见示例为 `20~500 GB`；其他部署模式的完整范围和步长以官方资源定义为准，不得猜测。
- 网络与可用区：`ZoneId` 必填。`VpcId` 与 `VSwitchId` 可选；两者均留空表示经典网络。使用专有网络时，交换机应位于目标可用区，可用已有 VPC/交换机 ID，也可引用同栈创建的网络资源。
- 计费：`PayType` 语义为 `Prepaid`（包年包月）或 `Postpaid`（按量付费）。schema `AllowedValues` 还接受同义或大小写别名（如 `PostPaid`、`PayAsYouGo`、`PrePaid`）；用户明确指定写法时逐字保留，不擅自改写。`Prepaid` 需要 `PeriodUnit` 与 `Period`；`PeriodUnit=year` 时 `Period` 为 `1~3`，`PeriodUnit=month` 时为 `1~9`。
- 冷存储与加密：`ColdStorageSize` 取值为 `0`（关闭）或 `800~1000000` GB，且仅 `Engine=hbaseue` 时有效。`EncryptionKey` 为云盘加密密钥 ID，未启用加密时为空；云盘版加密开启后无法关闭。
- 管理字段：`AutoRenewPeriod` 单位为月，默认 `0` 表示关闭自动续费；完整启用条件以官方文档为准。`ResourceGroupId` 可在资源组控制台查询，留空归属行为未在摘录中完整给出。`ClusterName` 的官方正文写 2~128 个字符且以字母开头，但 schema `AllowedPattern` 为 `^[a-zA-Z0-9_-]{2,30}$`；离线校验采用更严格的 schema 正则，稳妥命名取交集：2~30 位、字母开头、仅字母/数字/下划线/连字符。`DeletionProtection` 控制集群释放保护，默认 `false`；`SecurityIPList` 支持英文逗号分隔的 IP 白名单，设为 `127.0.0.1` 会拒绝所有地址访问。

可用 `Fn::GetAtt` 输出的属性为 `ClusterId`、`ServiceConnAddrs`、`SlbConnAddrs`、`ThriftConn`、`UiProxyConnAddrInfo`、`ZkConnAddrs`。除 `ClusterId` 外，连接地址类输出为复合结构；引用内部字段前先查官方 schema，不得凭字段名推断层级。

## 三可用区 MultiZoneCluster 的能力与边界

字段依据：[ALIYUN::HBase::MultiZoneCluster 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster)。

`ALIYUN::HBase::MultiZoneCluster` 的必填直接属性包括 `ArbiterVSwitchId`、`ArbiterZoneId`、`ArchVersion`、`CoreDiskSize`、`CoreDiskType`、`CoreInstanceType`、`CoreNodeCount`、`Engine`、`EngineVersion`、`LogDiskSize`、`LogDiskType`、`LogInstanceType`、`LogNodeCount`、`MultiZoneCombination`、`PayType`、`PrimaryVSwitchId`、`PrimaryZoneId`、`StandbyVSwitchId`、`StandbyZoneId`。

- 可用区与网络：三组 `PrimaryZoneId`/`PrimaryVSwitchId`、`StandbyZoneId`/`StandbyVSwitchId`、`ArbiterZoneId`/`ArbiterVSwitchId` 全部必填；每个交换机必须位于对应可用区，整体满足 `MultiZoneCombination`。支持组合在购买页或调用 `DescribeMultiZoneAvailableRegions` 查询。`VpcId` 可选，但不替代三组交换机字段。
- 引擎与架构：`Engine` 只能为 `hbaseue`，`EngineVersion` 与 `ArchVersion` 只能为 `2.0`。
- Core 节点：`CoreInstanceType` 用 `DescribeAvailableResource` 查询；`CoreNodeCount` 为 `2~20` 且为 2 的倍数；`CoreDiskType` 可取 `cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`，不含 `cloud_essd_pl1`；`CoreDiskSize` 为 `400~64000 GB`，步长 `40 GB`。
- Log 节点：`LogInstanceType` 文档提示用 `DescribeInstanceType` 查询，使用前按当前官方 API 文档核实；`LogNodeCount` 为 `4~400` 且为 4 的倍数；`LogDiskType` 取值与 Core 相同；`LogDiskSize` 为 `400~64000 GB`，步长 `40 GB`。
- 官方资料列出的同名可选管理字段为 `AutoRenewPeriod`、`ClusterName`、`DeletionProtection`、`MasterInstanceType`、`Period`、`PeriodUnit`、`ResourceGroupId`、`SecurityIPList`、`VpcId`；同名不等于约束完全相同，使用前按各自资源文档核对。资料未列出 `ZoneId`、`NodeCount`、`VSwitchId`、`DiskSize`、`DiskType`、`ColdStorageSize`、`EncryptionKey`，不要把 `Cluster` 字段直接套用到本资源。
- 输出属性与 `Cluster` 相同；连接地址类输出同样为复合结构，引用子字段前查官方 schema。

## 复用已有资源与同栈创建

- 复用已有 VPC/交换机：调用方能提供已核实 ID 时，用参数引用并填入 `VpcId`/`VSwitchId` 或多可用区的对应 `*VSwitchId`。这适合网络已由其他系统管理、ROS 栈只需管理 HBase 集群的场景。
- 同栈创建网络：仅当用户要求该栈拥有并管理网络生命周期时才声明网络资源，并在 HBase 属性中引用其返回 ID。网络资源的具体类型和属性以 ROS 官方资源目录为准，不虚构。
- 不要为了“更完整”而强制新建网络或补齐可选默认值；也不要把多可用区三组必填交换机改成单字段 `VSwitchId`。

## 易错边界

- 引擎枚举：`Cluster.Engine` 允许 `hbase`/`hbaseue`/`bds`；`MultiZoneCluster.Engine` 仅 `hbaseue`，且 `EngineVersion`、`ArchVersion` 均固定 `2.0`，不要跨资源套用。
- 磁盘类型：`Cluster.DiskType` 含 `cloud_essd_pl1`；`MultiZoneCluster.CoreDiskType`/`LogDiskType` 的取值列表不含 `cloud_essd_pl1`，且为必填。
- 节点与磁盘字段：`Cluster` 用 `NodeCount` 加 `DiskSize`/`DiskType`；`MultiZoneCluster` 拆分为 Core/Log 两组节点数与磁盘字段，名称与范围不同，不可互换。
- 网络字段：`Cluster` 用 `ZoneId` 加可选 `VpcId`/`VSwitchId`；`MultiZoneCluster` 用三组 `*ZoneId`/`*VSwitchId`（全部必填）加 `MultiZoneCombination`，不要把单字段 `VSwitchId` 写法套用到本资源。

## 官方资料

- `ALIYUN::HBase::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster
- `ALIYUN::HBase::MultiZoneCluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster
- 云数据库 HBase 产品文档：https://help.aliyun.com/zh/hbase/
