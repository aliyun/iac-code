# 查询已有 ClickHouse 集群

适用资源：`DATASOURCE::ClickHouse::DBCluster`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster)）。

## 何时采用

- 集群已存在（控制台、其他栈或历史部署创建），模板需要读取集群详情用于 `Outputs`、下游资源配置或运维核对。
- 本资源只读：不创建、不修改集群。在 `Resources` 中声明后，输出可像普通资源属性一样经 `Fn::GetAtt` 获取。
- 只需传递集群 ID 时可直接 `Ref` 参数，不必声明本资源；集群在同一模板中创建时直接引用创建资源的输出。是否引入查询的选型判断见主入口。

## 依赖与配置判断

- `Properties.DBClusterId`（string，必填）：待查询的已有集群实例 ID，官方拼写为大写 B 的 `DBClusterId`；通常经 String 参数 `Ref` 传入。
- `Properties.RefreshOptions`（string，可选）：栈更新时数据源资源的刷新策略，`AllowedValues` 为 `Always`、`Never`；`Never` 表示更新时不刷新。默认值与 `Always` 的完整语义未在离线摘要给出（描述被截断），需要时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster)，不据摘录推断。
- 需要按环境参数启用或跳过查询及其输出时，在资源与输出上写 `Condition`，条件用 `Fn::Equals` 定义；这是 ROS 通用能力（写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)），条件名与取值由用户需求决定，不是 ClickHouse 产品限制。
- 数据源的 `Ref` 返回值未在离线摘要给出；取具名属性优先用 `Fn::GetAtt`，确需 `Ref` 语义时先查官方 schema 确认。

## 输出属性（Fn::GetAtt）

离线官方摘要共列 41 项输出，按用途分组如下；名称与大小写须逐字一致，各字段类型与含义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster)为准：

- 身份与归属：`AliUid`、`Bid`、`Category`、`CommodityCode`、`DBClusterId`、`DBClusterName`、`DBClusterType`、`ResourceGroupId`、`ZoneId`。
- 网络与连接：`ConnectionString`、`DBClusterIPArrayName`、`DbClusterNetworkType`、`Port`、`PublicConnectionString`、`PublicIpAddr`、`PublicPort`、`SecurityIps`、`VSwitchId`、`VpcCloudInstanceId`、`VpcId`、`VpcIpAddr`。
- 规格与引擎：`DbNodeClass`、`DbNodeCount`、`DbNodeStorage`、`Engine`、`EngineVersion`、`StorageType`。
- 计费与生命周期：`CreateTime`、`ExpireTime`、`IsExpired`、`LockMode`、`LockReason`、`MaintainTime`、`PaymentType`。
- 能力与状态：`EncryptionKey`、`EncryptionType`、`ScaleOutStatus`、`SupportBackup`、`SupportHttpsPort`、`SupportMysqlPort`、`SupportOss`。

典型用途：把 `ConnectionString` / `Port` / `VpcId` 传给需要连接集群的下游资源；用 `EngineVersion`、`DbNodeClass` 等做条件判断或输出展示；用 `IsExpired`、`LockMode` 排查集群不可用问题。

## 易错边界

- 输出前缀不统一：`DBClusterId`、`DBClusterName`、`DBClusterType`、`DBClusterIPArrayName` 用 `DB` 前缀，而 `DbClusterNetworkType`、`DbNodeClass`、`DbNodeCount`、`DbNodeStorage` 用 `Db` 前缀；须逐字对照清单，不能凭统一前缀猜测大小写。
- `Fn::GetAtt` 属性名必须在该资源的官方输出清单内；API/SDK 返回字段名不等于 ROS 输出名，清单外名称或错误大小写都会导致校验失败。
- 与 SynDb 接线时的集群 ID 拼写差异（`DBClusterId` / `DbClusterId`）及先查后同步的组合片段见[将 RDS 数据同步到 ClickHouse](knowledge://clouds/aliyun/products/clickhouse/sync-rds-to-clickhouse.md)。
- 本资源只查询；集群的创建、变配、删除不在本页范围。查询成功不代表集群可连通、可写或账号可用，同步失败排查按同步专题核对两侧账号与网络配置。
