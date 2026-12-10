# 云备份（Cloud Backup，HBR）

云备份是阿里云统一灾备平台，提供备份、容灾与策略化归档能力：保护 ECS 整机、ECS 上的数据库与文件系统、NAS、OSS，以及自建机房的文件、数据库、虚拟机与大规模 NAS 数据。产品能力见[什么是云备份](https://help.aliyun.com/zh/cloud-backup/product-overview/what-is-hbr)。

ROS 中的 HBR 资源围绕“备份仓库（Vault）—备份快照—恢复任务”组织：仓库存放备份数据，快照由备份计划或客户端备份产生，恢复任务把快照数据写回目标客户端或实例。本页三个资源都不创建快照或客户端，这些前置对象必须先就绪。

## 核心选型

- **复用还是新建仓库**：仓库由控制台或其他栈长期管理、需要多栈共享时，用数据源只读查询；需要本栈管理生命周期时才新建。仓库类型、加密与冗余方式创建后不可更改，新建前必须定案。
- **恢复是一次性任务**：`ALIYUN::HBR::RestoreJob` 全部属性必填且不可更新，调整参数即发起新任务；它依赖已存在的快照与客户端/实例，新建空仓库没有快照、无从恢复。

## ALIYUN::HBR::Vault：创建备份仓库

创建存放备份数据的仓库，随栈管理生命周期。必填 `VaultName`（1–64 字符，可更新）与 `VaultType`（`STANDARD` 标准仓库 / `OTS_BACKUP` Tablestore 备份库，创建后不可改）；加密方式（服务托管或 KMS 自定义密钥）与冗余方式（LRS/ZRS）只能在创建时决定，选 KMS 加密需已有可用的 KMS 密钥。创建决策、可更新边界、查询刷新与全部返回值见[创建与复用备份仓库](knowledge://clouds/aliyun/products/hbr/vault.md)，属性定义见[ALIYUN::HBR::Vault schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)。

## DATASOURCE::HBR::Vault：查询已有备份仓库

按必填的 `VaultId` 只读查询一个已有仓库：不创建、不修改，也不把仓库纳入本栈生命周期。返回值与 `ALIYUN::HBR::Vault` 相同（共 28 项），经 `Fn::GetAtt` 读取。查询输入、刷新策略与返回值语义见[创建与复用备份仓库](knowledge://clouds/aliyun/products/hbr/vault.md)，属性定义见[DATASOURCE::HBR::Vault schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)。

## ALIYUN::HBR::RestoreJob：发起恢复任务

把 `SnapshotId` 指定快照的数据恢复到 `TargetPath`。九项属性全部必填且不可更新；`SourceType` 描述恢复来源、`RestoreType` 描述恢复目的地，两侧类型需要一致，客户端/实例标识按各自侧的类型条件提供；`VaultId` 指源客户端所在的备份仓库。模式配对、最小片段与结果观测见[从备份快照恢复数据](knowledge://clouds/aliyun/products/hbr/restore.md)，属性定义见[ALIYUN::HBR::RestoreJob schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-restorejob)。

## 通用操作判断

ROS 资源的必填项、枚举与返回值以资源 schema 为准；摘录未覆盖的细节（如 `Tags` 子结构、`RefreshOptions` 默认值）通过 ROS `GetResourceType` 查询完整定义，不要从 HBR OpenAPI（如 CreateRestoreJob）的参数条件或枚举反推 ROS 行为。

## 相关文档

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：通用模板结构、条件部署与校验链路
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数元数据与分组
