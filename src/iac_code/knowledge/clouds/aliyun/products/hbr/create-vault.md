# 创建备份仓库（ALIYUN::HBR::Vault）

## 何时采用

仓库需要随本栈一起交付、由本栈统一管理生命周期，或要按业务、环境隔离备份数据时，用 `ALIYUN::HBR::Vault` 在栈内创建。仓库已存在、只需读取属性时改用[复用与查询已有备份仓库](knowledge://clouds/aliyun/products/hbr/reuse-vault.md)，不要重复创建。资源定义见[官方 ALIYUN::HBR::Vault](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)。

## 先定名称与仓库类型

`VaultName` 与 `VaultType` 是必填属性：

- `VaultName`：仓库名称，1–64 字符；`Description`（可选）为仓库描述，0–255 字符。
- `VaultType`：`STANDARD`（普通备份仓库，面向常规备份对象）或 `OTS_BACKUP`（Tablestore/OTS 备份仓库），按被保护的数据源选择，不得写入其他取值。

最短局部片段（仅示意 `Properties`，非完整模板）：

```json
"Properties": {
  "VaultName": "<仓库名称>",
  "VaultType": "STANDARD"
}
```

## 可选能力怎么选

以下属性均可选，只在业务需要且满足启用条件时写入，不要主动补默认值（约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)）：

- `EncryptType`：源数据加密方式，取值 `HBR_PRIVATE`（HBR 完全托管，使用备份服务自带的加密机制）或 `KMS`（使用阿里云 KMS 服务自定义密钥加密）。官方定义确认其在 `VaultType` 为 `STANDARD` 或 `OTS_BACKUP` 时均有效。不需要加密时不写入。
- `KmsKeyId`：KMS 自定义密钥的 Key 或 Alias。官方定义确认 `EncryptType` 取 `KMS` 时本属性必填，`HBR_PRIVATE` 不需要。依赖：密钥须先在 KMS 中存在，本资源只引用其 Key 或别名，不创建密钥。
- `RedundancyType`：数据冗余类型。`LRS`（本地冗余）把数据冗余存放在同一可用区内多个设施的多台设备上，应对硬件失效；`ZRS`（同城冗余）把数据分散存放在同一地域的 3 个可用区，单个可用区不可用时仍可正常访问。选用 `ZRS` 前确认目标地域的可用区支持。
- `VaultStorageClass`：仓库存储类型，官方定义当前仅 `STANDARD`（标准存储），不要虚构其他档位。
- `ResourceGroupId`：资源组 ID，需要归属特定资源组时写入。
- `Tags`：资源标签，最多 20 项，列表项为 `{"Key": ..., "Value": ...}` 对象：`Key` 必填，1–128 字符；`Value` 可选，0–128 字符；两者均不能以 `aliyun` 或 `acs:` 开头，不能包含 `http://` 或 `https://`。

## 输出与引用

- 读取资源属性用 `Fn::GetAtt`，属性名拼写与大小写必须与官方输出列表完全一致（如 `VaultId`，不是 `VaultID`）。
- 常用输出：`VaultId`（仓库 ID，数据源引用与模板输出的关键属性）、`VaultName`、`VaultType`、`Description`、`RedundancyType`、`ResourceGroupId`、`VaultStorageClass`、`StorageSize`（使用量）、`CreateTime`、`UpdatedTime`、`VaultStatusMessage`（仓库处于 ERROR 状态时的状态信息）、`Tags`；排查时还会用到 `Replication`（是否为异地备份库）、`Dedup`（是否启用重删）、`SearchEnabled`（是否启用备份搜索）。含义与类型以官方页面为准。
- 官方输出属性共 28 项，本资源与 `DATASOURCE::HBR::Vault` 为同一组：BackupPlanStatistics、BytesDone、CreateTime、Dedup、Description、IndexAvailable、IndexLevel、IndexUpdateTime、LatestReplicationTime、PaymentType、RedundancyType、Replication、ReplicationProgress、ReplicationSourceRegionId、ReplicationSourceVaultId、ResourceGroupId、Retention、SearchEnabled、SourceTypes、StorageSize、Tags、TrialInfo、UpdatedTime、VaultId、VaultName、VaultStatusMessage、VaultStorageClass、VaultType（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault)、[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)）。
- 官方资源定义未列出本资源 `Ref` 的返回值；需要仓库 ID 时优先使用已核实的 `Fn::GetAtt` 取 `VaultId`，改用 `Ref` 前先核对官方文档。
- 同栈创建后又要查询仓库属性时，让数据源的 `Properties.VaultId` 引用本资源的 `VaultId` 输出，写法见[复用与查询已有备份仓库](knowledge://clouds/aliyun/products/hbr/reuse-vault.md)。

## 易错边界

- 漏写 `VaultType`，或写入枚举之外的仓库类型、存储类型。
- 选了 `KMS` 加密却漏写 `KmsKeyId`，或引用尚不存在的密钥。
- 标签键值超出长度限制、以 `aliyun`/`acs:` 开头或含 URL，导致校验失败。
- 把可选属性当作必填批量补齐默认值。
- 本页未覆盖的字段与版本差异，先按[核对资源定义与查询故障处理](knowledge://clouds/aliyun/products/hbr/verify-schema.md)查官方 schema，无法确认时在交付说明中注明，不臆造取值、枚举或嵌套层级。
