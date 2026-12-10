# 下载备份集（ALIYUN::DBS::Download）

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download

## 何时采用

需要把已有备份集导出为文件——存入自有 OSS Bucket，或生成临时下载链接——时创建该下载任务。该资源只创建下载任务，前提是源实例与备份数据已存在。必填属性为 `FormatType`（目标格式）与 `InstanceName`（实例 ID）。

## InstanceName 从哪里来

- 下载对象即备份计划的源端实例时，可取自计划数据源输出 `SourceEndpointInstanceId`。这只是场景选择，不是产品全局限制，见[查询已有备份计划](knowledge://clouds/aliyun/products/dbs/query-backup-plan.md)。最小局部片段（占位符，非命名建议）：

```json
"InstanceName": { "Fn::GetAtt": ["<PlanQueryLogicalID>", "SourceEndpointInstanceId"] }
```

- 其他情况由调用方直接提供实例 ID，如 `Ref` 一个 String 参数。

## 下载目标选 OSS 还是 URL

`TargetType` 取值为 `OSS`、`URL`（大写）。

- **OSS**：需要把备份集存入指定 Bucket 时选择。`TargetBucket`（Bucket 名称）、`TargetOssRegion`（Bucket 所在地域）、`TargetPath`（目的路径）三者均条件必填。`TargetBucket` 的摘录尾部另有被截断的附加说明，使用前核对官方文档。最小局部片段（占位符）：

```json
"TargetType": "OSS",
"TargetBucket": "<bucket>",
"TargetOssRegion": "<region>",
"TargetPath": "<path>"
```

- **URL**：生成临时下载链接时选择。`DownloadAddressDuration`（integer，秒）设置链接有效期，schema 范围 300–86400，默认 7200，仅在需要自定义有效期时设置；生效时长的完整说明在摘录中被截断，以官方文档为准。链接内容从输出 `DownloadAddressInfo` 获取。

## 备份集与下载类型怎么选

- `BakSetType` 取值为小写 `full`（下载全量备份集）、`pitr`（下载指定时间点备份集）。
- `BakSetId` 标识具体备份集。摘录标注可选但附有条件必填条款（"required if…"，原文截断），触发条件必须经官方 schema 核实，不得猜测，也不得默认其始终可选。
- 时间点下载用 `DownloadPointInTime`（string，UNIX 毫秒时间戳）指定时间；其完整适用条件与是否条件必填在摘录中被截断，使用前经官方 schema 核实，不得凭字段名推断触发条件。
- `BakSetSize` 为全量备份集大小，单位字节，类型是 string（不是数字）；可经 `DescribeBackups` 查询。

## 下载格式怎么选

`FormatType` 必填。官方摘录列出的取值为 `CSV`、`SQL`、`Parquet`、`Bson`、`qp.xb`，属常见示例，不是完整校验白名单；其中 `Bson` 的适用性说明在摘录中被截断。完整的格式定义与适用性以官方文档为准，不要凭记忆添加 `JSON` 等未列出取值。

## 删栈时的清理行为

`DeleteBackupSetInOss`（boolean）控制删除栈时是否删除 OSS 中的备份集，取值 `true`/`false`，默认 `true`。即默认删栈会连带清理备份数据；需要保留备份集时显式设为 `false`，保留策略应在建栈前决定。

## 输出

可用输出：`BakSetId`、`DownloadAddressInfo`、`InstanceName`、`TaskId`。以上即摘要给出的全部输出，也是本资源 `Fn::GetAtt` 的合法目标。

- `TaskId`：下载任务 ID，常用于栈输出或后续任务查询。
- `DownloadAddressInfo`：下载地址信息；内部结构未在摘录中给出，需要子字段时查询官方 schema，不得凭字段名推断嵌套层级。
- `BakSetId`、`InstanceName`：任务对应的备份集与实例。

## 易踩的坑

- 属性名以 ROS schema 为准，不从 DBS OpenAPI/SDK 参数名推断：备份集字段是 `BakSetId`，不是 `BackupSetId`。
- 摘录未列出 `BackupSetJobId`、`DownloadTaskName`、`TargetPathType` 等属性，未经 schema 核实不得凭记忆添加。
- 取值大小写按官方定义书写：`BakSetType` 为小写 `full`/`pitr`，`TargetType` 为大写 `OSS`/`URL`。
- 类型易错：`BakSetSize`、`DownloadPointInTime` 是 string；`DownloadAddressDuration` 是 integer。
- 摘录中该资源属性均为 `Properties` 下的一级平铺标量字段，未给出嵌套配置对象或列表项；遇到未列出的嵌套字段时查询官方 schema，并写明完整属性路径，不凭字段名推断层级。

## 约束不全时去哪里查

上述截断条款（`Bson` 适用性、`BakSetId` 条件必填触发条件、`DownloadPointInTime` 适用条件、`TargetBucket` 尾部说明、`DownloadAddressDuration` 生效时长说明、`DownloadAddressInfo` 结构）通过 ROS `GetResourceType`（`ResourceType=ALIYUN::DBS::Download`）或官方资源文档核实；仍无法确认时在交付说明中写明，不得虚构取值或约束。
