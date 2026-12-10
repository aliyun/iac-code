# 查询已有实例（DATASOURCE::MONGODB::Instance）

返回产品入口：[云数据库 MongoDB 版](knowledge://clouds/aliyun/products/mongodb/mongodb.md)。

`DATASOURCE::MONGODB::Instance` 按 `InstanceId` 只读查询一个已存在的 MongoDB 实例，不创建或修改云资源。复用栈外已有实例、读取实例网络与配置详情，或按环境条件开关查询时采用。字段约束依据[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance)。

## 查询输入与依赖

- `InstanceId`（string，必填）：待查询实例的 ID。官方描述写作 “The ID of the mongos”，分片集群（mongos/shard）场景的查询语义使用前核对官方文档。
- 查询同栈新建实例时，用 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}` 引用 `ALIYUN::MONGODB::Instance` 的输出，自动形成隐式依赖，确保实例创建完成后再查询；查询栈外实例时由已声明 String 参数传入。
- `RefreshOptions`（string，可选）：栈更新时的数据源刷新策略，AllowedValues [`Always`, `Never`]；`Never` 表示栈更新时从不刷新该数据源资源。希望查询结果随栈更新重新读取时不要写 `Never`。
- 输入由调用方参数提供时不写 `Default`：创建资源栈时未传值且无 `Default`，ROS 会报错；`Required` 仅影响控制台表单的前端必填展示，不参与后端参数校验，不能替代“不写 `Default`”表达必传（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 按参数开关查询时，资源与引用其输出的 `Outputs` 项挂相同（或逻辑相容）的 `Condition`，避免条件为假时引用未创建的资源；条件与输出语法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 可用输出（Fn::GetAtt）

按能力分组的输出属性（名称逐字保留）：

- 标识与规格：`InstanceId`、`DBInstanceDescription`、`DBInstanceType`、`KindCode`、`Engine`、`EngineVersion`、`DBInstanceClass`、`DbInstanceStorage`、`StorageEngine`、`ReplicationFactor`、`ReadonlyReplicas`、`LockMode`、`DBInstanceReleaseProtection`
- 计费与时间：`PaymentType`、`AutoRenew`、`AutoRenewDuration`、`CreateTime`、`ExpireTime`、`LastDowngradeTime`、`MaintainStartTime`、`MaintainEndTime`
- 网络与可用区：`NetworkType`、`ProtocolType`、`VpcId`、`VSwitchId`、`ZoneId`、`SecondaryZoneId`、`HiddenZoneId`、`VpcAuthMode`、`NetworkAddresses`、`ReplicaSetsConnections`、`MongosList`、`ShardList`
- 安全与账号：`AccountName`、`AccountDescription`、`SecurityGroupId`、`SecurityIps`、`SecurityIpList`、`SslStatus`、`SslExpiredTime`、`TdeStatus`
- 备份：`BackupInterval`、`BackupRetentionPeriod`、`EnableBackupLog`、`LogBackupRetentionPeriod`、`PreferredBackupPeriod`、`PreferredBackupTime`、`SnapshotBackupType`
- 其他：`Parameters`、`ResourceGroupId`、`Tags`

## 边界与查询入口

- 网络属性归属与跨资源字段名对照见主入口的核心选型与跨资源易错边界。
- `MongosList`、`ShardList`、`NetworkAddresses`、`ReplicaSetsConnections`、`Parameters`、`Tags` 为结构化输出，子字段路径未随官方 schema 摘录给出；引用内部字段前用 `GetResourceType` 查官方 schema，不得凭字段名推断层级。
- 本资源 `Ref` 返回值未在官方 schema 摘录中列出，使用前核对官方文档或 `GetResourceType`。

最短局部片段（占位符仅示意结构，参数需在 `Parameters` 中声明）：

```json
"Properties": {
  "InstanceId": {"Ref": "<实例ID参数名>"},
  "RefreshOptions": {"Ref": "<刷新策略参数名>"}
}
```
