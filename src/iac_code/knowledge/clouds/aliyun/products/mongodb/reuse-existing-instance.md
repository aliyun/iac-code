# 复用已有实例：查询与输出引用

资源类型 `DATASOURCE::MONGODB::Instance`，完整属性与输出定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance)。

## 何时采用

- 实例已经存在（其他栈、控制台或历史交付创建），模板只需要读取它的属性。本资源是只读查询，不创建、修改或删除实例。
- 同栈新建实例后需要网络、可用区或详情信息：创建资源的输出不含这些属性，必须补一个查询资源。
- 只需要实例 ID 时不必查询：创建资源已输出 `DBInstanceId`，直接引用即可。

## 依赖与写法

- `Properties.InstanceId`（string，必填）：定位待查询实例；实例 ID 由调用方或已声明参数传入。官方中文资源页将其描述为实例 ID；离线英文摘要提及 mongos（原文截断），分片集群实例的查询语义使用前核对官方文档。
- 查询同栈新建的实例时，用创建资源的输出建立隐式依赖，确保实例创建完成后再查询（最短局部片段，逻辑 ID 以实际模板为准）：

```json
"InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}
```

- `RefreshOptions`（string，可选）：栈更新时数据源刷新策略，AllowedValues 为 `Always`、`Never`，默认 `Never`。`Never` 表示栈更新时从不刷新该数据源，`Always` 表示栈更新时始终刷新；需要跟随实例变化时显式选 `Always`，不要依赖默认值（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance)）。
- 该资源的 `Ref` 返回值未在离线摘要中列出，需要时查官方定义；取属性统一用 `Fn::GetAtt`。

## 按判断目标选择输出（Fn::GetAtt）

可用输出按用途分组如下（名称逐字取自离线官方摘要，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance)）：

- 标识与规格：`InstanceId`、`DBInstanceDescription`、`DBInstanceType`、`KindCode`、`Engine`、`EngineVersion`、`DBInstanceClass`、`DbInstanceStorage`、`StorageEngine`、`ReplicationFactor`、`ReadonlyReplicas`、`LockMode`、`DBInstanceReleaseProtection`
- 计费与时间：`PaymentType`、`AutoRenew`、`AutoRenewDuration`、`CreateTime`、`ExpireTime`、`LastDowngradeTime`、`MaintainStartTime`、`MaintainEndTime`
- 网络与可用区：`NetworkType`、`ProtocolType`、`VpcId`、`VSwitchId`、`ZoneId`、`SecondaryZoneId`、`HiddenZoneId`、`VpcAuthMode`、`NetworkAddresses`、`ReplicaSetsConnections`、`MongosList`、`ShardList`
- 安全与账号：`AccountName`、`AccountDescription`、`SecurityGroupId`、`SecurityIps`、`SecurityIpList`、`SslStatus`、`SslExpiredTime`、`TdeStatus`
- 备份：`BackupInterval`、`BackupRetentionPeriod`、`EnableBackupLog`、`LogBackupRetentionPeriod`、`PreferredBackupPeriod`、`PreferredBackupTime`、`SnapshotBackupType`
- 其他：`Parameters`、`ResourceGroupId`、`Tags`

`MongosList`、`ShardList`、`NetworkAddresses`、`ReplicaSetsConnections`、`Parameters`、`Tags` 是结构化输出，子字段路径未随摘要给出；引用其内部字段前用 `ROS/GetResourceType` 确认层级，不得凭字段名推断。

## 易错边界

- 实例 ID：查询资源输出 `InstanceId`，输出列表中没有 `DBInstanceId`；`DBInstanceId` 是创建资源的输出。
- 存储：创建输入是 `DBInstanceStorage`，查询输出是 `DbInstanceStorage`，大小写不同。
- TDE：创建输入是 `TDEStatus`，查询输出是 `TdeStatus`。
- 计费：创建输入是 `ChargeType`，查询输出是 `PaymentType`。
- 状态：创建资源输出含 `DBInstanceStatus`，查询资源没有该输出；判断锁定状态用 `LockMode`。
- 白名单：创建输入是 `SecurityIPArray`（覆盖式更新，见 [网络接入与访问控制](knowledge://clouds/aliyun/products/mongodb/network-and-access.md)），查询输出是 `SecurityIps` / `SecurityIpList`，名称不同且不可互换。
- `Fn::GetAtt` 的属性名必须逐字匹配被取属性资源自身的合法输出，不能跨资源混用；不在输出列表内的字段先查官方 schema，无法确认则说明，不臆造。
