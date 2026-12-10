# 从备份快照恢复数据

本页是[云备份（HBR）主入口](knowledge://clouds/aliyun/products/hbr/hbr.md)的专题，说明 `ALIYUN::HBR::RestoreJob` 的前置依赖、模式配对与结果观测。

## 何时采用

需要把已有备份快照中的文件恢复回本地客户端或 ECS 实例时，声明一个 `ALIYUN::HBR::RestoreJob`。它是一次性恢复任务，不是持续保护策略；日常备份由备份计划或客户端完成，不在本资源范围内。

## 前置依赖

资源只发起恢复，不创建仓库、快照、客户端或实例，以下对象必须已存在：

- `SnapshotId` 指向的快照，且快照属于 `VaultId` 指定的仓库——`VaultId` 的含义是“待恢复的源客户端所在的备份库”。新建空仓库没有快照，无从恢复；仓库选型见[创建与复用备份仓库](knowledge://clouds/aliyun/products/hbr/vault.md)。
- 源侧与目标侧的客户端或 ECS 实例，按恢复模式提供对应标识。
- `TargetPath` 恢复目录。

## 模式配对：SourceType 与 RestoreType 各管一侧

`SourceType` 描述恢复来源，`RestoreType` 描述恢复目的地，[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-restorejob) 目前给出的取值都是 `FILE`（本地文件）与 `ECS_FILE`（ECS 文件）。条件按侧生效，不能互换：

- 来源侧看 `SourceType`：`FILE` 时提供 `SourceClientId`，`ECS_FILE` 时提供 `SourceInstanceId`。
- 目的地侧看 `RestoreType`：`FILE` 时提供 `TargetClientId`，`ECS_FILE` 时提供 `TargetInstanceId`。

[CreateRestoreJob API](https://help.aliyun.com/zh/cloud-backup/developer-reference/api-hbr-2017-09-08-createrestorejob) 明确“目前数据源类型与恢复目的地数据源类型需要一致”，编排时让 `SourceType` 与 `RestoreType` 取相同值。

## 必填口径与最小片段

当前资源 schema 将 `RestoreType`、`SnapshotId`、`SourceClientId`、`SourceInstanceId`、`SourceType`、`TargetClientId`、`TargetInstanceId`、`TargetPath`、`VaultId` 九项全部标记为必填且不可更新，上述模式条件叠加在必填标记之上。稳妥写法是九项全部显式声明，取值与所选模式一致，不要按条件省略字段。`TargetPath` 在所有模式下都必填（示例值 `/`），不存在“仅 `RestoreType=ECS_FILE` 时有效”的限制。

```yaml
Type: ALIYUN::HBR::RestoreJob
Properties:
  RestoreType: ECS_FILE
  SourceType: ECS_FILE
  SnapshotId: <快照 ID>
  VaultId: <源客户端所在仓库 ID>
  SourceClientId: <源客户端 ID>
  SourceInstanceId: <源 ECS 实例 ID>
  TargetClientId: <目标客户端 ID>
  TargetInstanceId: <目标 ECS 实例 ID>
  TargetPath: <恢复目录>
```

## 更新边界

全部属性不可更新：调整任何参数都意味着发起一个新的恢复任务（新的资源声明），不要期望对既有任务原地改参。

## 结果观测

返回值只有五项：`RestoreId`（恢复任务 ID，关键输出）、`RestoreType`、`SourceType`、`Status`、`ErrorMessage`。任务创建成功不等于数据恢复完成，用 `Fn::GetAtt` 读取 `Status` 与 `ErrorMessage` 判断进展与失败原因。仓库的 28 项属性不属于本资源，不要向 RestoreJob 索取。

## 易错边界

- `SourceType` 与 `RestoreType` 分别决定源侧、目标侧用哪个标识字段，写反会让条件对不上。
- 不要把 CreateRestoreJob OpenAPI 的参数条件或枚举照搬进 ROS：API 存在本资源没有的字段（如 `TargetFileSystemId`），必填与取值口径以 ROS 资源 schema 为准。
- 快照、客户端、实例都必须先就绪；把“仓库建好了”当成“可以恢复了”是常见误区。
