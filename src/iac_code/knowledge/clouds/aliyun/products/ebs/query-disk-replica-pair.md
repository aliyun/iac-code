# 查询已有云盘复制对

返回[块存储 EBS](knowledge://clouds/aliyun/products/ebs/ebs.md)。

`DATASOURCE::EBS::DiskReplicaPair` 是只读数据源，按复制对 ID 查询一个已存在的云盘异步复制对，不创建或变更云资源（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair)）。

## 何时采用

- 复制对由其他栈或流程管理，本模板只需读取其属性（如 `DiskId`、`Bandwidth`、`RPO`）用于输出或后续资源配置。
- 需要本栈创建并托管复制对时，改用 `ALIYUN::EBS::DiskReplicaPair`（见[创建云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-disk-replica-pair.md)）。

## 依赖与取值来源

- `ReplicaPairId`：必填 `string`，指向已存在的复制对。可由调用方 `String` 参数传入；也可引用同栈托管复制对的输出，例如 `{"Fn::GetAtt": ["<复制对逻辑ID>", "ReplicaPairId"]}`，使查询在该复制对之后处理。`<...>` 为占位符，不是命名建议。
- `RefreshOptions`：可选，控制栈更新时数据源资源的刷新策略；官方摘要 AllowedValues 为 `Always`、`Never`。摘录明确 `Never` 表示栈更新时从不刷新数据源资源；`Always` 的完整语义与默认值摘录截断，使用前查官方定义。

## 可引用输出与易错边界

可用 `Fn::GetAtt` 获取的输出属性与 `ALIYUN::EBS::DiskReplicaPair` 相同：`Bandwidth`、`CreateTime`、`Description`、`DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId`、`DiskId`、`DiskReplicaPairName`、`PaymentType`、`RPO`、`ReplicaPairId`、`ResourceGroupId`、`SourceZoneId`、`Tags`。

- `ReplicaPairId` 在本类型既是必填输入也是输出属性。
- 属性名区分大小写，须逐字取自清单；清单外属性或怀疑版本差异时，先查目标官方 schema。
- `DiskId` 返回生产主盘 ID，不是复制对 ID；复制对 ID 用 `ReplicaPairId`。
- 对 `ALIYUN::EBS::DiskReplicaPair`，`CreateTime` 与 `ReplicaPairId` 仅是输出属性，不是输入属性。
- `ALIYUN::EBS::DiskReplicaPairAddition` 仅有 `ReplicaGroupId`、`ReplicaPairId` 两个输出属性，不适用本清单（见[把复制对加入一致性复制组](knowledge://clouds/aliyun/products/ebs/add-replica-pair-to-consistent-group.md)）。
- 两类资源 `Ref` 的返回值未在摘要中给出；需要以 `Ref` 取资源标识时先查官方 schema。
