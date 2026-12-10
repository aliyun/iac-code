# 把复制对加入一致性复制组

返回[块存储 EBS](knowledge://clouds/aliyun/products/ebs/ebs.md)。

`ALIYUN::EBS::DiskReplicaPairAddition` 把一个已存在的云盘异步复制对加入一个已存在的复制对一致性组，建立成员关系；它不创建云盘、复制对或一致性组（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapairaddition#concept-08d537b)）。

## 何时采用

- 多组云盘的异步复制关系需要统一纳入一致性复制组管理时，用本资源把已有复制对加入组。
- 复制对尚不存在时，本资源不能代建：先声明 `ALIYUN::EBS::DiskReplicaPair`（见[创建云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-disk-replica-pair.md)）。
- 一致性复制组尚不存在时，本资源也不能代建；创建或管理一致性复制组的资源类型不在本页范围，需要时查官方资源目录与 schema。
- 加入成员关系不等同于启动或同步；具体状态与启动要求以官方操作文档为准。

## 依赖与前提

- `ReplicaPairId` 与 `ReplicaGroupId` 均为必填 `string`，且为 `Properties` 的直接子属性，分别指向要加入组的复制对和已存在的一致性复制组。复制对 ID 可调用 `DescribeDiskReplicaPairs` 查询已有值，或经 `Fn::GetAtt` 取自本模板已声明的 `ALIYUN::EBS::DiskReplicaPair` 的 `ReplicaPairId` 输出，形成依赖。
- 一致性复制组的容灾地域与可用区需与异步复制从盘（灾备端）的地域和可用区相同；复制对与复制组的状态限制以官方操作文档为准（[创建并启动一致性复制组](https://help.aliyun.com/zh/ecs/user-guide/create-a-replication-pair-consistent-group)）。
- 两个 ID 名称相近，绑定参数时不得互换。

## 易错边界

- 本资源仅提供 `ReplicaGroupId`、`ReplicaPairId` 两个输出属性；复制对资源与数据源资源的 14 属性清单不适用于本类型。
- `ReplicaPairId` 在本类型既是必填输入也是输出属性；在 `ALIYUN::EBS::DiskReplicaPair` 中它仅是输出属性。跨类型复用表达式前先核对各自清单。
- `Ref` 本资源的返回值未在摘要中给出；需要以 `Ref` 取资源标识时先查官方 schema。
- 本资源的其他条件必选项以官方资源定义为准，不得凭 `ALIYUN::EBS::DiskReplicaPair` 的字段或 API/SDK 参数推断本资源的属性与层级。
