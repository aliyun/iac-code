# 创建云盘异步复制对

返回[块存储 EBS](knowledge://clouds/aliyun/products/ebs/ebs.md)。

`ALIYUN::EBS::DiskReplicaPair` 在 ROS 栈中创建并管理一个云盘异步复制对：生产端由 `DiskId`（主盘 ID）与 `SourceZoneId`（生产站点可用区）描述，灾备端由 `DestinationDiskId`（备盘 ID）、`DestinationRegionId`（灾备地域）与 `DestinationZoneId`（灾备可用区）描述；五个字段均为必填 `string`，且为 `Properties` 的直接子属性（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)）。

## 何时采用

- 业务需要跨可用区或跨地域容灾，且希望复制对的创建、更新和删除由本栈托管。
- 复制对已存在、只需读取属性时，改用 `DATASOURCE::EBS::DiskReplicaPair`（见[查询已有云盘复制对](knowledge://clouds/aliyun/products/ebs/query-disk-replica-pair.md)）；要把已有复制对纳入一致性复制组时，改用 `ALIYUN::EBS::DiskReplicaPairAddition`（见[把复制对加入一致性复制组](knowledge://clouds/aliyun/products/ebs/add-replica-pair-to-consistent-group.md)）。

## 依赖与前提

- 本资源不创建云盘：`DiskId` 与 `DestinationDiskId` 必须指向已存在的云盘。盘 ID 可由调用方 `String` 参数提供，也可引用同栈已声明的云盘资源；云盘资源本身的类型与约束不在本页范围，需要时查官方资源目录与 schema。
- 生产端与灾备端位置分别指定：灾备端可与生产端处于不同可用区或不同地域，分别对应跨可用区或跨地域容灾。
- 创建后以输出属性 `ReplicaPairId` 标识复制对，可作为数据源或加入组资源的输入。

## 会影响配置结论的字段

- `Bandwidth`：异步复制带宽，单位 Kbps；官方摘要 AllowedValues 为 `10240`、`20480`、`51200`、`102400`，其中 10240 Kbps 即 10 Mbps，其余档位换算不要外推。
- `RPO`：官方描述为一致性组设置的 RPO，单位秒；当前仅支持 `900`。
- `Period` 与 `PeriodUnit`：购买时长相关。`Period` 官方摘要 AllowedValues 为 `1`、`2`、`3`、`6`、`12`、`24`、`36`、`60`；`PeriodUnit` 仅允许 `Month` 且默认 `Month`。官方摘要把 `Period` 的条件必填表述为 `ChargeType = PrePay`，而本资源的 ROS 付费属性名是 `PaymentType`、属性列表中没有 `ChargeType`；该联动与 `PaymentType` 枚举未确认前，不得臆造取值，也不得把 API 侧参数名当作 ROS 属性。
- `Description`：长度 2~256 个英文或中文字符；开头限制在摘要中截断，完整规则以官方资源定义为准。
- `DiskReplicaPairName`：长度 2~128 个字符，须以字母开头；其余字符集规则摘录截断，以官方定义为准。
- `ResourceGroupId` 与 `Tags`：资源组与标签归属。`Tags` 最多 20 项，列表项结构未在摘要中给出，填写 `Properties.Tags[n].<字段>` 前先查官方 schema。

可选字段仅在需要对应能力或满足启用条件时写入；未确认取值时不要猜测。

## 易错边界

- `ReplicaPairId` 与 `CreateTime` 在本类型仅是输出属性，不是输入属性；不要写入 `Properties`。
- 输出 `DiskId` 是生产主盘 ID，不是复制对 ID；复制对标识用 `ReplicaPairId`。
- 本类型与数据源类型的输出属性清单一致；`ALIYUN::EBS::DiskReplicaPairAddition` 仅有 `ReplicaGroupId`、`ReplicaPairId` 两个输出属性，不适用该清单。
- 字段约束、枚举或层级存疑时，按[核对字段约束与查询入口](knowledge://clouds/aliyun/products/ebs/field-constraint-lookup.md)处理。
