# 云备份（Cloud Backup，HBR）

云备份（Cloud Backup）是阿里云统一灾备平台，为 ECS 整机、ECS 数据库、文件系统、NAS、OSS，以及自建机房内的文件、数据库、虚拟机和大规模 NAS 提供备份、容灾保护与策略化归档管理（[什么是云备份](https://help.aliyun.com/zh/cloud-backup/product-overview/what-is-hbr)、[产品主页](https://help.aliyun.com/zh/cloud-backup/)）。备份数据存放在备份仓库（Vault）中，仓库是开展备份的前置资源。ROS 中围绕仓库的两类常用操作：`ALIYUN::HBR::Vault` 创建仓库，`DATASOURCE::HBR::Vault` 按 `VaultId` 只读查询已有仓库；其余 HBR 能力以官方产品文档为准。

## 核心选型：复用已有仓库还是同栈创建

- **复用**：仓库已由控制台、其他栈或人工建好，本栈只需其 ID 或属性时，用 `DATASOURCE::HBR::Vault` 查询，避免重复建仓；它不创建云端资源，仓库生命周期不由本栈管理。查询入参、刷新策略与条件查询见[复用与查询已有备份仓库](knowledge://clouds/aliyun/products/hbr/reuse-vault.md)。
- **新建**：仓库要随本栈交付、统一生命周期，或按业务、环境隔离备份数据时，用 `ALIYUN::HBR::Vault` 创建。必填 `VaultName` 与 `VaultType`，类型按被保护对象选择：`STANDARD`（普通备份仓库）或 `OTS_BACKUP`（Tablestore 备份仓库）。命名、加密、冗余、标签等配置判断见[创建备份仓库](knowledge://clouds/aliyun/products/hbr/create-vault.md)。
- **同栈先建后查**：数据源的 `VaultId` 用 `Fn::GetAtt` 引用仓库资源的 `VaultId` 输出，形成显式依赖，写法见复用专题。
- 需要按环境开关决定是否创建或查询时，两类资源都可挂接 `Condition` 条件部署；引用数据源的输出须挂同一条件，见复用专题。

## 关键约束

- `VaultType` 官方枚举仅 `STANDARD`、`OTS_BACKUP`；存储类型 `VaultStorageClass` 官方定义仅 `STANDARD`（标准存储），不要虚构归档等其他档位（[ALIYUN::HBR::Vault 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)）。
- 查询必填 `VaultId`，目标仓库须已存在（[DATASOURCE::HBR::Vault 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)）。
- 仓库 ID 经 `Fn::GetAtt` 取 `VaultId` 输出，供同栈数据源引用或写入模板输出；两类资源提供同一组输出属性，完整清单与拼写边界见创建专题。
- 加密（`EncryptType`/`KmsKeyId`）、冗余（`RedundancyType`）、标签（`Tags`）是可选能力，只在业务需要且满足启用条件时配置：KMS 加密引入对已有 KMS 密钥的前置依赖，同城冗余涉及地域可用区条件，启用前按创建专题核对。

## 字段核对与校验

字段、枚举、条件必填或输出拼写不确定时，先查官方资源定义再落笔，不臆造取值或嵌套层级。查询顺序、工具选择、语法校验与故障区分见[核对资源定义与查询故障处理](knowledge://clouds/aliyun/products/hbr/verify-schema.md)。语法校验通过仅证明模板结构正确，不代表云端库存、权限、部署或运行时健康已验证。

## 相关 Wiki

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：通用模板结构、引用与条件机制
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty` 等参数元数据

## 官方资料

- [云备份产品文档](https://help.aliyun.com/zh/cloud-backup/)
- [ALIYUN::HBR::Vault 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)
- [DATASOURCE::HBR::Vault 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)
