# 云备份（Cloud Backup，HBR）

云备份是阿里云统一灾备平台，可为 ECS 整机、ECS 数据库、文件系统、NAS、OSS，以及自建机房内的文件、数据库、虚拟机和大规模 NAS 提供备份、容灾保护与策略化归档管理。产品能力见[什么是云备份](https://help.aliyun.com/zh/cloud-backup/product-overview/what-is-hbr)。

编写 ROS 模板时，先区分**备份仓库、仓库查询、恢复任务**：创建仓库不等于已有备份，查询仓库不会创建资源，创建恢复任务也不等于恢复已经完成。

## 创建或复用备份仓库

### 使用 `ALIYUN::HBR::Vault` 创建仓库

适用于由当前栈创建备份仓库。`VaultName`、`VaultType` 必填；`VaultType=STANDARD` 表示标准备份仓库，`OTS_BACKUP` 表示 Tablestore 备份仓库。仓库类型、加密、KMS 密钥和冗余方式有创建后不可更新的约束，应在创建前确认。仓库本身不会自动产生备份计划或可恢复快照。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)

配置联动、更新边界及仓库 ID 的引用方式见[备份仓库创建、复用与查询](knowledge://clouds/aliyun/products/hbr/vault-operations.md)。

### 使用 `DATASOURCE::HBR::Vault` 查询仓库

适用于已有仓库 ID、需要在模板中读取单个仓库信息的场景。它是声明在 `Resources` 中的只读数据源，`Properties.VaultId` 必填，不会创建仓库或备份。复用栈外仓库时可由调用方提供 ID；查询同栈新建的仓库时，通过 `Fn::GetAtt` 读取 `ALIYUN::HBR::Vault` 的 `VaultId`，同时建立依赖。如果只需新仓库已有的输出，直接读取 Vault 输出即可，不必额外声明数据源。[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)

`RefreshOptions` 控制栈更新时是否刷新查询，不代表后台定时同步。复用与刷新选择见[备份仓库创建、复用与查询](knowledge://clouds/aliyun/products/hbr/vault-operations.md)。

## 从备份快照恢复

### 使用 `ALIYUN::HBR::RestoreJob` 发起恢复

适用于基于 `VaultId` 对应仓库中的既有 `SnapshotId` 创建恢复任务。它不负责创建仓库、产生快照、安装备份客户端或创建 ECS 实例；这些对象及恢复目标须已就绪，新建空仓库不能满足快照前提。

源端定位方式由 `SourceType` 决定，目标端定位方式由 `RestoreType` 决定，两者不能互相替代。本页依据的官方 schema 将九个 String 属性全部标为必填；模式条件不能被理解为可省略另一模式的必填属性。完整必填项、模式配对和运行前提见[从备份快照恢复](knowledge://clouds/aliyun/products/hbr/restore-operations.md)。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-restorejob)

## 条件、输出与运行时边界

- 数据源或恢复任务按 `Condition` 启用时，依赖其 `Fn::GetAtt` 结果的输出也应使用一致条件，避免在资源未启用的分支仍求值。
- `Fn::GetAtt` 的属性名必须属于目标资源的官方返回值。Vault 与其数据源可读取 `VaultId`、`VaultName`、`VaultStatusMessage` 等仓库信息；RestoreJob 使用自己的 `RestoreId`、`Status`、`ErrorMessage` 等输出，不能跨资源类型套用。
- 数据源的 `Properties.VaultId` 是查询入参，同名 `Fn::GetAtt` 属性是查询结果，二者位置和用途不同。
- 模板语法或 schema 校验通过，不证明仓库或快照存在、KMS/客户端/目标路径权限可用，也不证明备份或恢复已在运行时成功；取得 `RestoreId` 后仍需核对任务状态与目标端数据。

通用模板结构、条件机制与参数元数据不在本页重复，参见 [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)和[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。返回[产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)。
