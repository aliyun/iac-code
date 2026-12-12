# 已有集群信息查询：DATASOURCE::ClickHouse::DBCluster

回[云数据库ClickHouse 入口](knowledge://clouds/aliyun/products/clickhouse/clickhouse.md)。本页讲何时引入集群查询数据源、依赖什么、输出怎么选；同步任务侧的字段判断见[同步任务字段核对](knowledge://clouds/aliyun/products/clickhouse/syndb-sync-fields.md)。

## 何时采用与依赖

- 适用：集群已存在，模板需要它的连接串、端口、规格、引擎版本、计费或能力开关等事实，再据此配置同步或其他资源。
- 不适用：用户已直接提供集群 ID 且不需要其他集群事实时，直接传参即可，不必引入数据源。
- 依赖：`Properties.DBClusterId`（String，必填，官方拼写大写 B）指向一个已有集群。数据源只读查询，不创建、不修改、不删除集群；在 `Resources` 中声明，输出经 `Fn::GetAtt` 获取。
- 刷新策略：可选 `RefreshOptions` 控制栈更新时数据源是否刷新，`AllowedValues` 为 `Always`、`Never`，`Never` 表示更新时不刷新。默认值未在官方摘录中给出，需要确定默认行为时查官方 schema；希望每次更新都读到最新集群事实时显式写 `Always`，希望沿用首次查询结果时显式写 `Never`。

## 输出属性（Fn::GetAtt）

共 41 个，名称与大小写须逐字一致，按用途分组：

- 身份与归属：`AliUid`、`Bid`、`Category`、`CommodityCode`、`DBClusterId`、`DBClusterName`、`DBClusterType`、`ResourceGroupId`、`ZoneId`
- 网络与连接：`ConnectionString`、`DBClusterIPArrayName`、`DbClusterNetworkType`、`Port`、`PublicConnectionString`、`PublicIpAddr`、`PublicPort`、`SecurityIps`、`VSwitchId`、`VpcCloudInstanceId`、`VpcId`、`VpcIpAddr`
- 规格与引擎：`DbNodeClass`、`DbNodeCount`、`DbNodeStorage`、`Engine`、`EngineVersion`、`StorageType`
- 计费与生命周期：`CreateTime`、`ExpireTime`、`IsExpired`、`LockMode`、`LockReason`、`MaintainTime`、`PaymentType`
- 能力与状态：`EncryptionKey`、`EncryptionType`、`ScaleOutStatus`、`SupportBackup`、`SupportHttpsPort`、`SupportMysqlPort`、`SupportOss`

选择输出时按用途取具名属性：连接信息用 `ConnectionString`/`Port`/`VpcId`，容量与版本判断用 `DbNodeClass`/`DbNodeCount`/`DbNodeStorage`/`EngineVersion`，可用性风险用 `IsExpired`/`LockMode`/`LockReason`。各字段类型与含义以官方文档为准。

## 易错边界

- 前缀不统一：`DBClusterId`、`DBClusterName`、`DBClusterType`、`DBClusterIPArrayName` 用 `DB` 前缀，而 `DbClusterNetworkType`、`DbNodeClass`、`DbNodeCount`、`DbNodeStorage` 用 `Db` 前缀，须逐字对照清单。
- 跨资源拼写：数据源是 `DBClusterId`，`ALIYUN::ClickHouse::SynDb` 的属性与输出是 `DbClusterId`，两者指同一集群 ID 但不可互换。
- `Fn::GetAtt` 只能使用上述清单（或官方 schema）中的属性名，不能把凭记忆或 API/SDK 返回字段想象出的名称当作 ROS 输出。
- 数据源的 `Ref` 返回值未在官方摘录中给出，需要时查官方 schema 确认；取具名属性优先用 `Fn::GetAtt`。
- 数据源不创建集群，也不代表集群可用；查询成功不等于库存、权限或运行时健康已验证。

## 离线校验点

- `DBClusterId` 必填且指向已有集群；`RefreshOptions` 如填写只能是 `Always` 或 `Never`。
- 输出属性名在 41 项清单内且大小写逐字一致；喂给 SynDb 时目标属性写作 `DbClusterId`。
- 未执行 `ValidateTemplate` 或部署时如实说明。

## 官方资料

- `DATASOURCE::ClickHouse::DBCluster` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/datasource-clickhouse-dbcluster
- `ALIYUN::ClickHouse::SynDb`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-clickhouse-syndb
