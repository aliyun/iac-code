# 创建与复用备份仓库

本页是[云备份（HBR）主入口](knowledge://clouds/aliyun/products/hbr/hbr.md)的专题，说明 `ALIYUN::HBR::Vault` 与 `DATASOURCE::HBR::Vault` 的选型、创建决策、更新边界与返回值使用。

## 何时新建、何时复用

- **复用已有仓库**：仓库由控制台、其他栈或备份计划长期管理，或需要多栈共享时，用 `DATASOURCE::HBR::Vault` 按 `VaultId` 查询。数据源资源只读，不创建、不修改仓库，删除栈也不会删除被查仓库。
- **同栈新建**：需要本栈管理仓库生命周期时用 `ALIYUN::HBR::Vault`，仓库随栈创建、随栈删除；需要长期保留的备份仓库不宜交由临时栈托管。
- **同栈创建又需要查询**：新建仓库自身的属性直接用 `Fn::GetAtt` 读取即可；只有跨栈引用，或需要在每次栈更新时重读仓库现状，才引入数据源资源，并让它依赖新建资源（`DependsOn`）。

## 创建时必须定案的决策

以下属性创建后不可更新；如需改变这些选择，应规划新的仓库，而不是指望原地更新：

- `VaultType`（必填）：`STANDARD` 为标准（普通）仓库，`OTS_BACKUP` 为 Tablestore 备份库，按要保护的数据源选择。
- `EncryptType`：`HBR_PRIVATE` 为云备份完全托管加密，`KMS` 为使用 KMS 自定义密钥；仅在 `VaultType` 为 `STANDARD` 或 `OTS_BACKUP` 时有效。选 `KMS` 时必须提供 `KmsKeyId`（CMK ID 或别名），密钥需事先存在，本资源不创建密钥。
- `RedundancyType`：`LRS` 在同一可用区内多设施、多设备冗余，抵御硬件故障；`ZRS` 在同一地域 3 个可用区冗余，单可用区失效仍可访问。按容灾等级与成本选择。
- `VaultStorageClass`：资源 schema 当前仅给出 `STANDARD`。

完整属性定义见[ALIYUN::HBR::Vault schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)。

## 创建后仍可调整的属性

`VaultName`（必填，1–64 字符）、`Description`（0–255 字符）、`ResourceGroupId`、`Tags`（最多 20 个）支持更新。`Tags` 的子结构在现有摘录中未给出，用 ROS `GetResourceType` 查询完整定义后再写，不要凭 SDK 或控制台经验推断。

## 查询与刷新策略

`DATASOURCE::HBR::Vault` 声明在 `Resources` 中，`VaultId` 是唯一必填查询条件；它同时也是返回值之一，注意区分查询输入与输出。资源可挂 `Condition` 控制是否查询。最小示例：

```yaml
Resources:
  ExistingVault:
    Type: DATASOURCE::HBR::Vault
    Properties:
      VaultId: <已有仓库 ID>
      RefreshOptions: Always
```

`RefreshOptions` 取 `Always`（每次栈更新都刷新查询）或 `Never`（不刷新），通用语义见[数据源资源通用属性说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-oos-parameter)。默认值未见文档说明：需要在栈更新时拿到仓库最新状态就显式写 `Always`，不要依赖默认行为。属性定义见[DATASOURCE::HBR::Vault schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)。

## 返回值与使用边界

两类资源都通过 `Fn::GetAtt` 返回同一组 28 项属性：`BackupPlanStatistics`、`BytesDone`、`CreateTime`、`Dedup`、`Description`、`IndexAvailable`、`IndexLevel`、`IndexUpdateTime`、`LatestReplicationTime`、`PaymentType`、`RedundancyType`、`Replication`、`ReplicationProgress`、`ReplicationSourceRegionId`、`ReplicationSourceVaultId`、`ResourceGroupId`、`Retention`、`SearchEnabled`、`SourceTypes`、`StorageSize`、`Tags`、`TrialInfo`、`UpdatedTime`、`VaultId`、`VaultName`、`VaultStatusMessage`、`VaultStorageClass`、`VaultType`。完整定义见上述两个 schema 的返回值章节。

会改变使用方式的语义：

- 下游引用仓库 ID 用 `Fn::GetAtt` 取 `VaultId`（拼写是 `VaultId`，不是 `VaultID`）；`Ref` 的返回值未见文档说明，不要依赖。
- `StorageSize` 单位是字节，`Retention` 单位是天，`CreateTime`/`UpdatedTime` 是 UNIX 秒级时间戳；做容量与保留期判断时先统一单位。
- `Dedup` 表示是否重删，`SearchEnabled` 表示备份搜索能力，`Replication` 表示是否远端（镜像）仓库，`ReplicationProgress` 是向镜像仓库同步的进度。
- `VaultStatusMessage` 仅在仓库状态为 ERROR 时返回，且只对远端/镜像仓库有意义，不要当作常规健康检查字段。

## 易错边界

- 新建的空仓库没有任何快照，不能直接支撑恢复；先完成备份再谈恢复，见[从备份快照恢复数据](knowledge://clouds/aliyun/products/hbr/restore.md)。
- 加密、冗余、仓库类型创建后不可改，应作为创建评审项，而不是可迭代的参数。
- 数据源查询不会把仓库纳入本栈生命周期；要托管仓库必须用 `ALIYUN::HBR::Vault`。
