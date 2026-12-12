# 创建备份下载任务（ALIYUN::DBS::Download）

返回主入口：[DBS（数据灾备DDR）](knowledge://clouds/aliyun/products/dbs/dbs.md)

为已有备份集创建下载任务：把备份数据转换为目标格式，生成临时下载 URL 或转存到指定 OSS Bucket。资源不创建备份计划或备份集。属性与条件的完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)。

## 前提与取值来源

- `InstanceName`（必填，string）：实例 ID。可由调用方参数直接 `Ref` 提供；下载对象即备份计划的源端实例时，也可 `Fn::GetAtt` 取[备份计划查询数据源](knowledge://clouds/aliyun/products/dbs/dbs-backup-plan-query.md)的输出 `SourceEndpointInstanceId`。两种取值方式均有效；仅当下载对象就是该计划的源端实例时才用后一种，这不是产品全局限制。

```json
"InstanceName": { "Fn::GetAtt": ["<PlanQueryLogicalID>", "SourceEndpointInstanceId"] }
```

该引用会自动形成先查询计划、再创建下载任务的隐式依赖；只有顺序无法用引用表达时才另加 `DependsOn`。

- `BakSetId`、`BakSetSize`（均为 string）：备份集 ID 与全量备份集大小（单位字节），可经 DBS `DescribeBackups` 查询；`BakSetSize` 注意类型是 string 而非数值。

## 选择下载内容

- `BakSetType=full`：下载全量备份集，此时 `BakSetId` 必填。
- `BakSetType=pitr`：下载指定时间点的备份集，此时 `DownloadPointInTime` 必填；取值为字符串形式的 UNIX 毫秒时间戳（如 `1661331864000`），不要写成数字类型。

以上条件必填规则见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)。

## 格式选择

`FormatType`（必填，string）：目标格式，取值 `CSV`、`SQL`、`Parquet`、`Bson`、`qp.xb`，不含 `JSON`。`Bson` 仅适用 MongoDB 实例，`qp.xb` 仅适用 RDS MySQL 实例（见 [CreateDownload](https://help.aliyun.com/en/dms/developer-reference/api-dbs-2021-01-01-createdownload)）。格式须与源实例引擎匹配，按下游工具的导入要求选择。

## 选择下载目标

- `TargetType=URL`：输出限时下载链接，适合一次性取数。`DownloadAddressDuration`（integer）控制链接有效期，单位秒，范围 300–86400，默认 7200；仅在需要自定义有效期时设置。下载地址从输出 `DownloadAddressInfo` 获取，其子字段结构以官方 schema 为准，不得凭字段名推断嵌套层级。
- `TargetType=OSS`：转存 OSS，适合留存与二次处理。`TargetBucket`、`TargetOssRegion`、`TargetPath` 三者均必填；账号须具备 `AliyunDBSDefaultRole` 授权才能写入 Bucket，授权操作见官方资源定义指向的 RAM 资源授权说明。

OSS 目标的最短局部片段（其余属性省略）：

```json
"TargetType": "OSS",
"TargetBucket": "<BucketName>",
"TargetOssRegion": "<BucketRegion>",
"TargetPath": "<DestinationPath>"
```

## 删除行为与数据保留

`DeleteBackupSetInOss`（boolean，可选）控制删除资源栈（含替换更新删除旧任务资源）时是否连带删除 OSS 中已转存的备份集：`true` 删除、`false` 不删除；[中文官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)写默认 `false`（删栈不删除备份集）。它是唯一允许原地更新的属性，栈更新更换目标、格式或备份集会触发任务替换（须显式启用替换更新）。需要保留已转存数据时一律显式声明 `false`，不要省略该属性并假定默认保留——栈内可能已显式设为 `true`。默认值的中英文矛盾核实、替换后果与替换、删栈前的保护步骤见[迁移下载配置与保护已转存数据](knowledge://clouds/aliyun/products/dbs/dbs-download-migration.md)。

## 输出（Fn::GetAtt 的合法目标）

- `TaskId`：下载任务 ID，常用于栈 Outputs 或后续任务查询。
- `DownloadAddressInfo`：下载地址信息。
- `BakSetId`、`InstanceName`：任务对应的备份集与实例。

## 易错边界

- 属性名是 `BakSetId`，不是 `BackupSetId`；ROS 属性名以官方 schema 为准，不得从 DBS OpenAPI/SDK 参数名推断。
- 官方 schema 未收录 `BackupPlanId`、`BackupSetJobId`、`DownloadTaskName`、`TargetPathType` 等属性，不得凭记忆添加；对备份计划的依赖只能经实例 ID、备份集 ID 等真实字段表达；查证顺序见[字段查证与重试](knowledge://clouds/aliyun/products/dbs/schema-verification.md)。
- 枚举大小写敏感：`BakSetType` 用小写 `full`/`pitr`，`TargetType` 用大写 `OSS`/`URL`。
