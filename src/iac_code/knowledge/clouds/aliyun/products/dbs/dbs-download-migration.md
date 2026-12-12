# 迁移下载配置与保护已转存数据（ALIYUN::DBS::Download）

返回主入口：[DBS（数据灾备DDR）](knowledge://clouds/aliyun/products/dbs/dbs.md)

## 何时采用

- 把已有的备份下载配置纳入资源栈管理后，通过栈更新更换下载目标（`TargetType` 从 `URL` 改 `OSS`、更换 `TargetBucket`、`TargetOssRegion` 或 `TargetPath`）、目标格式 `FormatType`，或更换备份集（`BakSetId`、`BakSetType`、`DownloadPointInTime`）。
- 计划删除包含下载任务的资源栈，且 OSS 中已转存的备份集需要继续留存。

这些变更都涉及不可更新属性或资源删除，直接改模板可能触发任务替换并波及已转存数据；先按下文设置保护开关，再执行变更。任务的创建、取值来源与条件必填见[创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md)；本页只讲更新能力、替换后果与数据保留决策。

## 可更新与不可更新属性（官方允许更新列）

按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)属性表的「允许更新」列：

- 仅 `DeleteBackupSetInOss`（Boolean）允许更新（是），可经栈更新原地修改，不触发任务替换。
- 其余属性均不允许更新（否）：`BakSetId`、`BakSetSize`、`BakSetType`、`DownloadAddressDuration`、`DownloadPointInTime`、`FormatType`、`InstanceName`、`TargetBucket`、`TargetOssRegion`、`TargetPath`、`TargetType`。

按[替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)，修改不支持直接修改的属性须走替换更新：删除旧资源后按新配置重新创建，资源物理 ID 发生变化。更换目标（URL 改 OSS、换 Bucket 或路径）、换格式、换备份集或时间点都属于这类替换性变更。替换更新须显式启用（控制台「启用替换更新」开关，或 [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption=Enabled`，默认 `Disabled` 不允许替换）；未启用时，不可更新属性的变更无法经栈更新生效。官方 `ReplacementOption` 说明另注明「修改更新的优先级高于替换更新」，即支持原地修改的属性优先走修改更新；这不保证同一次提交中混合变更的执行顺序，保护开关仍按下文单独先更新。替换的后果：

- 任务 `TaskId` 变化，栈内经 `Fn::GetAtt` 的 `TaskId`、`DownloadAddressInfo` 输出对应新任务；外部系统留存的旧 `TaskId` 不会自动更新，下游引用需同步调整。
- 新任务是全新下载任务，须重新完成转存；旧任务资源被删除时，是否连带删除 OSS 中已转存的备份集由 `DeleteBackupSetInOss` 决定。

官方摘录未逐条写明各变更的替换行为，也未说明替换时对已转存数据的额外保护；上述结论由「允许更新」列与 ROS 通用更新规则得出，不要假定已归档数据会被自动保留。执行前用更改集预览确认哪些资源会被替换或删除（见[使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)，预览须同样启用替换更新，见下文步骤 3）。

## 默认值与删除语义（核实结论）

`DeleteBackupSetInOss`（boolean，可选）控制删除资源栈（含替换更新删除旧任务资源）时，是否连带删除 OSS 中已转存的备份集：`true` 删除，`false` 不删除。删除语义各官方来源一致；默认值经官方 schema 核实为 **`false`（删栈不删除备份集）**：

- [中文官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download)属性表约束列写明 `true：删除备份集。false（默认值）：不删除备份集`，即省略该属性时，删栈不删除 OSS 中已转存的备份集；同表「允许更新」列仅该属性为「是」。
- [英文站属性表](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dbs-download)同一行与 `GetResourceType` 属性摘要写 `default is true`，与中文官方 schema 不一致，属矛盾表述，不采信；以中文官方资源定义为准，不沿用「默认 true、删栈必删数据」的旧断言。
- 中英文页面的示例模板相同：参数 `Default: true` 只是示例选择，其描述中的 `default is true` 与英文摘要同源措辞，中文页面内也同时存在「默认 false」与 `default is true` 两种说法；示例既不能裁决属性表矛盾，也不能作为资源默认值的依据。示例 `Default` 与属性表默认值不一致并非孤例：同页 `DownloadAddressDuration` 的示例模板写 `Default: 2700`，属性表却写默认值 7200 秒。

操作结论：默认 `false` 表示「缺省不删除」，不是数据必然保留的保证——栈内或历史变更可能已显式设为 `true`。需要保留已转存数据时，一律在模板中显式声明 `"DeleteBackupSetInOss": false`，不要省略该属性并假定默认保留，并在删除或替换前核实栈中该属性的实际取值。需在当前环境复核时，按[字段查证与重试](knowledge://clouds/aliyun/products/dbs/schema-verification.md)查询 `GetResourceType`；其英文摘要与中文 schema 冲突时，以中文官方资源定义为准，并用更改集预览核对删除影响。

## 替换或删栈前的保护步骤

1. 纳入栈或更新前，先盘点目标 Bucket/路径中已转存的备份集清单，作为迁移后比对基线。删除语义按「可能删除本任务转存的备份集」对待：官方仅写明「是否在 OSS 中删除备份集」，未细化删除范围。
2. 需要保留数据时，先单独执行一次栈更新，只把 `DeleteBackupSetInOss` 设为 `false`。该属性允许原地更新，这一步不触发替换、不影响现有任务。
3. 确认开关生效成功后，再提交更换目标、格式或备份集的替换性变更并启用替换更新。先用更改集预览确认影响：预览也要启用替换更新（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset) 的 `ReplacementOption=Enabled`，默认 `Disabled`，仅 `ChangeSetType=UPDATE` 时生效），否则预览不会显示替换与随之而来的删除影响。替换删除旧任务时按已生效的 `false` 设置处理，预期不删除 OSS 备份集；官方未细化替换场景的清理行为，完成后仍须按基线到 Bucket 核对既有对象仍在。
4. 换 Bucket 或路径时优先选新路径，避免与既有归档混写；迁移完成后按基线比对确认既有对象仍在，再决定旧任务与旧数据的清理。
5. 删除整个资源栈前，同样先确认栈内该属性为 `false` 再删栈；只有确需清理 OSS 备份集、且确认数据没有其他消费方时才显式设为 `true`。
6. 保留下来的 OSS 备份集不再随栈生命周期管理，后续留存与清理由用户自行决定。

## 易错边界

- 不要在同一次更新里同时修改删除开关与不可更新属性：无法确认开关在旧任务被删除前已生效，「顺便」改为 `false` 不构成保护；拆成上述两次更新，先确认保护再触发替换。
- 开关语义仅针对 OSS 中的备份集（官方描述原文），不要据此推断会删除 DBS 侧源备份集；源备份集的保留由备份计划的保留策略决定，见[查询已有备份计划](knowledge://clouds/aliyun/products/dbs/dbs-backup-plan-query.md)。
- 只有 `DeleteBackupSetInOss` 的变更不触发替换；不要期望原地换目标、格式或备份集，也不要把旧 `TaskId` 当作稳定标识写入下游。
- URL 改 OSS 时的条件必填（`TargetBucket`、`TargetOssRegion`、`TargetPath`）与 `AliyunDBSDefaultRole` 授权仍按[创建备份下载任务](knowledge://clouds/aliyun/products/dbs/dbs-download.md)执行，本页不重复其示例。
- 官方摘录未说明替换过程中下载任务的中断行为与已转存数据的保护机制；依赖前先经官方文档或更改集预览核实，不得臆断。
