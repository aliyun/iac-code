# 查询已有备份计划（DATASOURCE::DBS::BackupPlan）

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/datasource-dbs-backupplan

## 何时采用

栈内需要引用**已有**备份计划的详情（源端实例、备份策略、存储位置、跨账号配置等）供后续资源取值或栈输出时，使用该数据源。它是只读查询，不创建或修改云端资源；计划尚不存在时，不能用该类型同栈创建，需先通过其他方式建好计划再查询。

唯一必填属性是 `BackupPlanId`（string），指向已有备份计划，由调用方提供。

## 栈更新时的刷新决策

`RefreshOptions` 控制栈更新时数据源的刷新策略，schema 允许值为 `Always`、`Never`。摘录显示 `Never` 表示栈更新时从不刷新该数据源（原文截断）；`Always` 的刷新时机与默认值在摘录中被截断，使用前经 ROS `GetResourceType`（`ResourceType=DATASOURCE::DBS::BackupPlan`）或官方定义核实。模板若依赖计划的最新状态（例如源端实例已变更），先核实刷新语义再选策略，不要默认栈更新会自动重新查询。

## 查询结果怎么用

仅以下输出可作为该数据源 `Fn::GetAtt` 的合法目标（官方输出列表），按用途分组；字段语义以官方文档为准：

- 计划标识与基础信息：`BackupPlanId`、`BackupPlanName`、`BackupGatewayId`、`DatabaseType`、`InstanceClass`、`PaymentType`、`ResourceGroupId`、`CreateTime`，常用于栈输出回显与核对查询目标。
- 备份策略：`BackupMethod`、`BackupObjects`、`BackupPeriod`、`BackupRetentionPeriod`、`BackupStartTime`、`BackupStorageType`、`EnableBackupLog`、`DuplicationArchivePeriod`、`DuplicationInfrequentAccessPeriod`，用于核对备份覆盖范围与保留配置。
- 源端信息：`SourceEndpointInstanceId`、`SourceEndpointInstanceType`、`SourceEndpointRegion`、`SourceEndpointDatabaseName`、`SourceEndpointSid`、`SourceEndpointUserName`。下载对象即计划源端实例时，`SourceEndpointInstanceId` 可作为下载任务实例 ID 的来源，见[下载备份集](knowledge://clouds/aliyun/products/dbs/download-backup-set.md)。
- 跨账号与存储：`CrossAliyunId`、`CrossRoleName`、`OssBucketName`。

## 易踩的坑

- 不得对本数据源 `Fn::GetAtt` 取 `BakSetId`、`TaskId` 或备份集 ID 列表——它们不在输出列表内；`Fn::GetAtt` 的目标属性必须在上方输出列表内，不得引用未列出字段。
- 本数据源属性为 `Properties` 下的一级平铺字段，摘要未给出嵌套配置对象；遇到未列出字段先查官方 schema。
