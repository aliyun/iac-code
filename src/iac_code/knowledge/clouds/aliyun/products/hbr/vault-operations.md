# 备份仓库创建、复用与查询

[返回云备份产品入口](knowledge://clouds/aliyun/products/hbr/hbr.md)

本专题适用于 `ALIYUN::HBR::Vault` 与 `DATASOURCE::HBR::Vault`：先确定仓库生命周期是否由当前栈管理，再决定是否需要数据源读取额外属性。备份计划、备份数据源和快照不由这两个类型自动创建；仅有仓库并不代表已经产生可恢复备份。

## 新建仓库前的配置决策

官方资源定义将 `VaultType`、`EncryptType`、`KmsKeyId`、`RedundancyType` 标为不允许更新，应在创建前确认；`VaultName`、`Description`、`ResourceGroupId`、`Tags`、`VaultStorageClass` 标为允许更新。不要把后续栈更新当作原地切换前一组配置的依据。

- **类型与名称**：`VaultType` 必填，`STANDARD` 是标准备份仓库，`OTS_BACKUP` 是 Tablestore 备份仓库，应按保护对象选择。`VaultName` 同样必填，长度为 1～64 个字符。
- **源数据加密**：`EncryptType` 可取 `HBR_PRIVATE` 或 `KMS`，默认为 `HBR_PRIVATE`，适用于上述两种仓库类型。选择 `KMS` 时必须同时提供 `KmsKeyId`，其值可为 KMS 用户主密钥（CMK）的 ID 或密钥别名；仓库资源不会代为创建密钥，密钥状态与调用权限仍需另行确认。
- **数据冗余**：`RedundancyType` 可取 `LRS` 或 `ZRS`，默认为 `LRS`。LRS 在同一可用区内以多设备冗余应对硬件故障；ZRS 将数据分布到同一地域的三个可用区，以应对单个可用区故障。ZRS 是同城冗余，不代表跨地域容灾。
- **存储类型**：`VaultStorageClass` 当前仅列 `STANDARD`（标准存储），官方标为允许更新；不要把它与不可更新属性混为一组，也不要从其他存储产品推断额外取值。
- **组织与标签**：`Description` 长度为 0～255 个字符，`ResourceGroupId` 指定资源组。`Tags` 最多 20 项，每项采用 `Key`/`Value` 结构；`Key` 必填且长度为 1～128 个字符，`Value` 可选且长度为 0～128 个字符，二者均不能以 `aliyun`、`acs:` 开头或包含 `http://`、`https://`。

完整属性、更新能力和输出以 [`ALIYUN::HBR::Vault` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)为准。加密、冗余、资源组和标签等可选能力按实际需求配置，不为“字段齐全”而补值。

## 复用已有仓库与同栈查询

**仓库由当前栈创建**：使用 `ALIYUN::HBR::Vault`。若还需通过数据源读取仓库信息，可同时声明 `DATASOURCE::HBR::Vault`，并将其查询入参写为：

```json
"VaultId": {"Fn::GetAtt": ["<VaultLogicalId>", "VaultId"]}
```

该引用同时表达数据依赖。若只需 `VaultId` 或可直接从 Vault 读取的其他输出，不必为了“配套完整”增加数据源。官方 Vault 定义说明 `Ref` 返回 `VaultId`；也可用 `Fn::GetAtt` 显式读取 `VaultId`，不要把 `VaultName` 当作仓库 ID。

**仓库由其他栈或控制台管理**：只在需要读取仓库信息时声明数据源，由调用方提供现有 ID：

```json
"VaultId": {"Ref": "<VaultIdParameter>"}
```

只需把现有 ID 传给其他资源时，可直接使用调用方参数，不必仅为转发 ID 增加数据源。数据源本身只读，不替代仓库创建，也不会产生备份或快照。输入与输出的完整定义见 [`DATASOURCE::HBR::Vault` 官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)。

## 更新刷新与结果判读

`RefreshOptions` 控制**栈更新时**的数据源刷新策略：`Never` 为默认值，更新时不刷新；`Always` 为更新时始终刷新。需要重新读取仓库状态时选择 `Always`。它只属于数据源，不是 Vault 属性，也不负责刷新备份数据或进行后台定时同步。

仓库资源和该数据源均通过 `Fn::GetAtt` 提供仓库信息。常用判断属性包括 `VaultStatusMessage`（仓库处于 ERROR 状态时的状态信息）、`StorageSize`（仓库使用情况）、`Replication`（是否为远端备份仓库）以及 `CreateTime`/`UpdatedTime`。属性名和大小写必须与官方输出一致；输出仓库字段不代表备份或恢复任务已经成功。

数据源的 `Properties.VaultId` 是查询条件，`Fn::GetAtt` 中的 `VaultId` 是结果属性。前者用于定位仓库，后者用于读取结果，不要混淆。完整输出见 [`DATASOURCE::HBR::Vault` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)；恢复依赖见[从备份快照恢复](knowledge://clouds/aliyun/products/hbr/restore-operations.md)。
