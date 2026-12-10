# 查询已有 MongoDB 实例信息（DATASOURCE::MONGODB::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

何时采用：复用已有实例、需要在模板中读取实例详情时声明本资源；只读，不创建或修改云资源。新建实例见[创建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md)。资源定义见 [DATASOURCE::MONGODB::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance)；以下约束依据该文档与 GetResourceType 属性摘要。

## 查询输入与依赖

- `InstanceId`（string，必填）：目标实例 ID。两种来源：复用已有实例时由参数传入；查询同栈新建实例时用 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}` 引用 `ALIYUN::MONGODB::Instance`，形成隐式依赖，确保实例创建完成后再查询。
- 官方摘录中 `InstanceId` 描述提及 mongos（原文截断）；分片集群（mongos/shard）的查询语义使用前核对官方文档。
- `RefreshOptions`（string，可选）：栈更新时数据源的刷新策略，AllowedValues [`Always`, `Never`]。需要栈更新时重读实例最新详情选 `Always`；`Never` 表示栈更新时从不刷新该数据源资源。

## 可用输出（Fn::GetAtt）

按能力分组，属性名逐字使用：

- 标识与规格：`InstanceId`、`DBInstanceDescription`、`DBInstanceType`、`KindCode`、`Engine`、`EngineVersion`、`DBInstanceClass`、`DbInstanceStorage`、`StorageEngine`、`ReplicationFactor`、`ReadonlyReplicas`、`LockMode`、`DBInstanceReleaseProtection`
- 计费与时间：`PaymentType`、`AutoRenew`、`AutoRenewDuration`、`CreateTime`、`ExpireTime`、`LastDowngradeTime`、`MaintainStartTime`、`MaintainEndTime`
- 网络与可用区：`NetworkType`、`ProtocolType`、`VpcId`、`VSwitchId`、`ZoneId`、`SecondaryZoneId`、`HiddenZoneId`、`VpcAuthMode`、`NetworkAddresses`、`ReplicaSetsConnections`、`MongosList`、`ShardList`
- 安全与账号：`AccountName`、`AccountDescription`、`SecurityGroupId`、`SecurityIps`、`SecurityIpList`、`SslStatus`、`SslExpiredTime`、`TdeStatus`
- 备份：`BackupInterval`、`BackupRetentionPeriod`、`EnableBackupLog`、`LogBackupRetentionPeriod`、`PreferredBackupPeriod`、`PreferredBackupTime`、`SnapshotBackupType`
- 其他：`Parameters`、`ResourceGroupId`、`Tags`

`MongosList`、`ShardList`、`NetworkAddresses`、`ReplicaSetsConnections`、`Parameters`、`Tags` 为结构化输出，子字段路径未随官方摘录给出；引用内部字段前用 `ROS/GetResourceType` 查目标 schema，不得凭字段名推断层级。该资源 `Ref` 返回值未在摘录中列出，使用前核对官方文档或 GetResourceType。

## 易错属性名（与创建资源对照）

- 实例 ID：本资源输出 `InstanceId`，输出列表不含 `DBInstanceId`；`DBInstanceId` 是 `ALIYUN::MONGODB::Instance` 的输出。
- 大小写：存储输出为 `DbInstanceStorage`（实例输入是 `DBInstanceStorage`）；TDE 输出为 `TdeStatus`（实例输入是 `TDEStatus`）。`Fn::GetAtt` 属性名必须逐字匹配目标资源自身的合法输出，不得跨资源混用。
- 计费：本资源输出用 `PaymentType`，实例输入用 `ChargeType`。
- 状态：本资源输出不含 `DBInstanceStatus`（那是创建资源的输出）；锁定状态用 `LockMode`。
- 白名单：`SecurityIps` / `SecurityIpList` 是只读输出；修改白名单走实例属性或全局模板，见[配置 IP 白名单](knowledge://clouds/aliyun/products/mongodb/ip-whitelist.md)。
