# 查询已有云盘异步复制对

本专题覆盖 ROS 数据源 `DATASOURCE::EBS::DiskReplicaPair` 的选择、复用决策与输出引用；完整属性和最新约束以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair)为准。

## 何时采用

- 只需要读取一个已存在复制对的属性（例如主盘、备盘、站点、带宽、RPO）用于 `Outputs` 或传给其他资源，不需要创建云资源。
- 需要建立新的复制关系或修改复制对本身时，不用数据源，改用[创建云盘异步复制对](knowledge://clouds/aliyun/products/ebs/create-disk-replica-pair.md)。

## 复用已有资源还是同栈创建

- **同栈创建后查询**：复制对由本模板 `ALIYUN::EBS::DiskReplicaPair` 创建时，把托管资源的 `ReplicaPairId` 输出传给数据源，形成显式依赖：

```json
{"Fn::GetAtt": ["<复制对逻辑ID>", "ReplicaPairId"]}
```

- **复用栈外既有复制对**：复制对由其他栈或控制台管理时，`ReplicaPairId` 由调用方参数提供，模板不绑定特定复制对 ID：

```json
{"Ref": "<复制对ID参数>"}
```

- 两种方式都要求 ID 指向已存在的复制对；数据源只查询，不会创建或修复复制对。是否声明托管资源取决于复制对是否归本栈管理，而不是取决于是否需要读取属性。

## 资源依赖

- `ReplicaPairId`（string，必填）：要查询的复制对 ID，是 `Properties` 直接子属性。
- `RefreshOptions`（string，可选）：栈更新时数据源资源的刷新策略。官方摘录给出的 AllowedValues 为 `Always`、`Never`；`Never` 表示更新时从不刷新数据源资源，`Always` 的完整语义与默认值在摘录中截断，更新行为敏感时先查官方资源文档。

## 输出引用

`ALIYUN::EBS::DiskReplicaPair` 与 `DATASOURCE::EBS::DiskReplicaPair` 提供相同的 14 个输出属性，经 `Fn::GetAtt` 读取，属性名区分大小写：

`Bandwidth`、`CreateTime`、`Description`、`DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId`、`DiskId`、`DiskReplicaPairName`、`PaymentType`、`RPO`、`ReplicaPairId`、`ResourceGroupId`、`SourceZoneId`、`Tags`

- `Fn::GetAtt` 只能以模板中已声明的资源为目标；参数与伪参数不能作为被取属性的资源。
- `DiskId` 返回生产主盘 ID，`DestinationDiskId` 返回灾备备盘 ID，`ReplicaPairId` 才是复制对标识。
- 对数据源而言，`ReplicaPairId` 既是必填输入也是输出；对托管资源而言，它只是输出。
- 清单外属性或疑似版本差异时，先查官方资源文档再写入模板；两类资源的 `Ref` 返回值未在摘录中给出。

## 容易踩什么坑

- 把数据源当创建资源：它只读，复制对 ID 必须已存在。
- 引用跨栈资源：被 `Fn::GetAtt` 引用的资源必须与本数据源在同一模板中声明；栈外对象只能通过参数传 ID。
- 刷新行为想当然：默认值未确认，更新时是否重新读取属性要先确认或显式设置。
- 输出清单当输入清单：可引用输出不等于可写入 `Properties` 的输入属性。

## 官方来源

- `DATASOURCE::EBS::DiskReplicaPair` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair
- `ALIYUN::EBS::DiskReplicaPair` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310
