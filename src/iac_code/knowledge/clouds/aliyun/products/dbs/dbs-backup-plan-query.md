# 查询已有备份计划（DATASOURCE::DBS::BackupPlan）

返回主入口：[DBS（数据灾备DDR）](knowledge://clouds/aliyun/products/dbs/dbs.md)

按 `BackupPlanId`（必填，string）只读查询已有备份计划的详情，不创建或修改任何云端资源；计划必须已存在，由调用方提供。新建备份计划不属于该类型的能力，应经 DBS 控制台/API 另行创建后，再以计划 ID 接入本数据源。属性与输出定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dbs-backupplan)；字段或层级不确定时按[字段查证与重试](knowledge://clouds/aliyun/products/dbs/schema-verification.md)核实。

## 刷新策略

`RefreshOptions`（可选）：栈更新时数据源的刷新策略，取值 `Always`（栈更新时重新查询）或 `Never`（栈更新时不刷新），大小写敏感。计划配置可能在栈外被修改，需要跟踪最新配置时选 `Always`；默认值与完整语义以官方资源定义为准。

## 输出与用途

仅[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dbs-backupplan)列出的输出可作 `Fn::GetAtt` 目标，完整清单以官方为准。影响设计与排查的输出：

- `BackupPlanId`、`BackupPlanName`：常用于栈 Outputs 回显查询目标。
- `SourceEndpointInstanceId`：计划源端实例 ID，用于衔接下载任务的 `InstanceName`；配合 `SourceEndpointInstanceType`（数据库所在位置）、`SourceEndpointRegion`、`SourceEndpointDatabaseName` 确认下载对象是否就是该计划的源端。
- `DatabaseType`：数据库类型，决定下载格式可选范围。
- `EnableBackupLog`：是否开启增量日志备份。
- 备份策略与存储：`BackupMethod`（备份方式）、`BackupPeriod`（全量备份周期）、`BackupStartTime`（全量备份开始时间）、`BackupRetentionPeriod`（备份数据保留时间）、`BackupStorageType`（内置存储类型）、`OssBucketName`（备份数据所在 OSS Bucket）。
- 存储沉降：`DuplicationInfrequentAccessPeriod`（转为低频访问存储时间）、`DuplicationArchivePeriod`（转为归档冷备存储时间）。
- 跨账号备份：`CrossAliyunId`（跨阿里云账号 UID）、`CrossRoleName`（跨账号 RAM 角色名）。

## 用查询结果决定下载方案

- 格式匹配：先读 `DatabaseType` 确认源端引擎，再按[创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md)的格式匹配要求选 `FormatType`，不要假定某种格式对所有引擎通用。
- 时间点取数：`EnableBackupLog` 表明是否开启增量日志备份；未开启时不要假定可按任意时间点（`BakSetType=pitr`）取数，先确认可用的时间点范围，否则改用全量备份集。增量数据下载的前提见[手动下载备份集](https://help.aliyun.com/zh/dms/download-backup-sets-manually)。
- 选哪一份数据：结合 `BackupRetentionPeriod` 与两个沉降时间，判断目标时间的数据是否仍在保留期内、是否已转低频或归档冷备，再决定下载全量备份集还是时间点数据；目标备份集即将过期时先延长保留时间再下载，避免下载过程中因过期导致任务失败（见上引操作文档）。
- 同栈顺序：仅当下载对象就是该计划的源端实例时，才用 `SourceEndpointInstanceId` 衔接下载任务的 `InstanceName`；引用写法与依赖效果见[创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md)。

## 易错边界

- 输出不含备份集 ID 或下载任务信息（如 `BakSetId`、`TaskId`），不得从本数据源获取备份集列表，也不得引用未列出的输出。
- 计划的 `OssBucketName` 是备份数据所在 Bucket，与下载任务的 `TargetBucket`（导出目标 Bucket）不是同一概念，不要互相代入。
