# 从备份快照恢复

[返回云备份产品入口](knowledge://clouds/aliyun/products/hbr/hbr.md)

`ALIYUN::HBR::RestoreJob` 用于基于既有备份仓库中的快照创建恢复任务，适用于仓库、快照及恢复目标已经明确的场景。它不是备份计划，也不会创建仓库、快照、客户端或 ECS 实例。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-restorejob)

## 何时采用，依赖什么

- `VaultId` 指定备份所在仓库，`SnapshotId` 指定待恢复的既有备份快照。只有仓库 ID 而没有可恢复快照，不能完成恢复准备。
- 源端客户端或源 ECS 实例用于定位备份来源，目标客户端或目标 ECS 实例用于定位恢复目标。相应对象须已存在并可由 ID 定位；恢复任务不会根据 ID 自动创建它们。
- 若仓库由同栈 `ALIYUN::HBR::Vault` 创建，可用 `Fn::GetAtt` 将其 `VaultId` 传给恢复任务并建立依赖，但仍须另行取得有效 `SnapshotId`；创建 Vault 本身不会产生备份快照。
- 目标目录的实际存在性、访问条件和写权限由目标环境保证。模板校验或资源创建成功不证明路径可用、数据已经恢复或恢复结果已经验证。

## 分别判断源端与目标端模式

本页依据的官方 ROS schema 将以下九个 String 属性全部标为必填且不可更新：

- **备份定位**：`VaultId`、`SnapshotId`。
- **源端选择与定位**：`SourceType`、`SourceClientId`、`SourceInstanceId`。
- **目标端选择与定位**：`RestoreType`、`TargetClientId`、`TargetInstanceId`、`TargetPath`。

“某字段在一种模式下使用”不等于可以从 ROS `Properties` 中省略其他必填属性：

- **源端看 `SourceType`**：`FILE` 表示本地文件，使用 `SourceClientId` 指定源备份客户端；`ECS_FILE` 表示 ECS 文件，使用 `SourceInstanceId` 指定源 ECS 实例。
- **目标端看 `RestoreType`**：`FILE` 使用 `TargetClientId` 指定目标客户端；`ECS_FILE` 使用 `TargetInstanceId` 指定目标 ECS 实例。
- **恢复路径**：`TargetPath` 是将备份数据恢复到的目标目录，schema 同样将其列为必填。官方属性说明还限定它仅在 `RestoreType=ECS_FILE` 时有效；“必填”与“仅在特定模式生效”应分别核对，不能因此省略属性或把它套用到 `FILE` 模式。

`SourceType` 与 `RestoreType` 是独立的条件基准，不要互相套用客户端、实例或路径规则，也不要根据其他 API/SDK 扩展 ROS 枚举。现有资料未完整说明所有跨模式组合及非生效 ID 的可接受取值；需要为这些必填项提供值时，先核对目标版本的[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-restorejob)或操作文档，不要臆造空字符串、伪 ID 或占位路径。

## 读取任务结果与排查错误

恢复任务的 `Fn::GetAtt` 输出为 `ErrorMessage`、`RestoreId`、`RestoreType`、`SourceType`、`Status`。通常用以下局部表达式输出恢复任务 ID，再结合 `Status` 和 `ErrorMessage` 检查任务状态与错误：

```json
{"Fn::GetAtt": ["<RestoreJobLogicalId>", "RestoreId"]}
```

取得 `RestoreId` 只说明已取得任务标识，不代表恢复执行完成。应读取恢复任务自身的输出并核对目标端数据；仓库的 `VaultStatusMessage` 只描述仓库 ERROR 状态，不能替代恢复任务的 `Status`/`ErrorMessage`，两类资源的输出列表不能混用。

排查时先区分模板/schema 错误与运行时恢复失败：前者核对类型、九项必填属性、引用及模式配对；后者依据任务状态和错误信息检查快照、客户端、实例、目标目录及权限。不要把重复提交同一模板当作通用的恢复重试机制。仓库的创建与复用见[备份仓库创建、复用与查询](knowledge://clouds/aliyun/products/hbr/vault-operations.md)。
