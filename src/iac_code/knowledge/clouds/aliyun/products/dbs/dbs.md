# DBS（数据灾备DDR）

数据灾备 DBS 为数据库提供备份计划、备份集管理与备份下载能力，支持把备份数据转换为可分析格式导出。ROS 侧围绕已有备份资产提供两类资源：查询已有备份计划（`DATASOURCE::DBS::BackupPlan`，只读数据源）与为已有备份集创建下载任务（`ALIYUN::DBS::Download`）。两者都不创建备份计划或备份集，源实例与备份数据必须已存在。

## 核心选型

- 只需读取已有备份计划的配置（源端、备份策略、存储等）→ 用 `DATASOURCE::DBS::BackupPlan`，按 `BackupPlanId` 查询，不产生云端变更。
- 需要把备份数据导出为限时下载链接（临时人工取数）或转存到指定 OSS Bucket（归档、程序化消费）→ 用 `ALIYUN::DBS::Download`，以 `TargetType=URL` 或 `OSS` 选择目标。
- 复用与同栈创建：两类资源都只能复用已有资产；需要在栈内新建备份计划时属其他资源类型，按 ROS 资源目录核实，不能用数据源代替创建。
- 依赖链条：源实例 → 备份计划 → 备份集 → 下载任务。同栈组合时先查询计划，再创建下载任务；下载任务能否引用数据源输出 `SourceEndpointInstanceId` 作为 `InstanceName`，取决于下载对象是否就是该计划的源端实例，条件与写法见[创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md)。

## 关键约束

- `ALIYUN::DBS::Download` 必填 `FormatType`、`InstanceName`，格式须与源实例引擎匹配；条件必填与取值细节见[创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md)。
- 转存 OSS 须同时提供 `TargetBucket`、`TargetOssRegion`、`TargetPath`，并完成 `AliyunDBSDefaultRole` 授权。`DeleteBackupSetInOss` 决定删栈（含替换删除旧任务）时是否连带删除 OSS 中已转存的备份集，[中文官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)写默认 `false`（不删除）；不要依赖默认，保留数据一律显式设 `false`。默认值的中英文矛盾核实与删除语义见[迁移下载配置与保护已转存数据](knowledge://clouds/aliyun/products/dbs/dbs-download-migration.md)。
- 配置迁移：仅 `DeleteBackupSetInOss` 允许原地更新，更换下载目标（URL 改 OSS、换 Bucket 或路径）、格式或备份集会触发任务替换（删旧建新、`TaskId` 变化，须显式启用替换更新，更改集预览同样要启用）；替换或删栈前先单独一次原地更新把开关设为 `false` 保护已转存数据，决策步骤见[迁移下载配置与保护已转存数据](knowledge://clouds/aliyun/products/dbs/dbs-download-migration.md)。
- 下载任务不挂接备份计划：`ALIYUN::DBS::Download` 没有 `BackupPlanId` 属性；备份集 ID 也不在数据源输出中，须由调用方提供或经 DBS `DescribeBackups` 查询。
- 数据源仅 `BackupPlanId` 必填，须指向已有计划；只有官方列出的输出可作 `Fn::GetAtt` 目标。

## 资源指导与专题

| 资源 | 用途 | 专题与官方定义 |
|---|---|---|
| `DATASOURCE::DBS::BackupPlan` | 按 `BackupPlanId` 只读查询已有备份计划详情 | [查询已有备份计划](knowledge://clouds/aliyun/products/dbs/dbs-backup-plan-query.md) · [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dbs-backupplan) |
| `ALIYUN::DBS::Download` | 为已有备份集创建下载任务，输出临时 URL 或转存 OSS；配置迁移与数据保护另有专题 | [创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md) · [配置迁移与数据保护](knowledge://clouds/aliyun/products/dbs/dbs-download-migration.md) · [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download) |

- 字段、枚举或条件必填不确定时，按[字段查证与重试](knowledge://clouds/aliyun/products/dbs/schema-verification.md)核实，不得凭记忆虚构。
