# 创建云盘异步复制对

本专题覆盖 ROS 资源 `ALIYUN::EBS::DiskReplicaPair` 的采用时机、依赖与配置判断；完整属性和最新约束以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)为准。

## 何时采用

- 生产站点主盘与灾备站点备盘已存在，需要建立异步复制关系，实现跨可用区或跨地域容灾（[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)）。
- 希望复制对随 ROS 栈统一创建、更新和释放，并把 `ReplicaPairId` 作为后续查询或依赖的标识。
- 只读取既有复制对属性、不需要管理其生命周期时，不用本资源，改用[查询已有云盘异步复制对](knowledge://clouds/aliyun/products/ebs/query-disk-replica-pair.md)。

## 依赖什么

- **既有云盘**：`DiskId` 是生产站点主盘 ID，`DestinationDiskId` 是灾备站点备盘 ID；本资源只管理复制对，不创建云盘。盘 ID 可由调用方参数传入，或用 `Ref` 引用同模板已声明的盘资源；云盘自身的类型与约束以对应官方资源文档为准。
- **站点位置**：`SourceZoneId` 表示生产站点可用区，`DestinationRegionId` 表示灾备站点地域，`DestinationZoneId` 表示灾备站点可用区。地域与可用区语义相近，绑定时不要互换。
- **必填输入**：`DiskId`、`SourceZoneId`、`DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId` 均为 `Properties` 直接子属性；官方摘要未给出嵌套配置对象。

最短局部片段（占位符由业务命名替换，不是完整模板）：

```json
"Properties": {
  "DiskId": {"Ref": "<主盘ID参数>"},
  "SourceZoneId": {"Ref": "<生产可用区参数>"},
  "DestinationDiskId": {"Ref": "<备盘ID参数>"},
  "DestinationRegionId": {"Ref": "<灾备地域参数>"},
  "DestinationZoneId": {"Ref": "<灾备可用区参数>"}
}
```

## 配置决策

- **带宽**：`Bandwidth` 为异步复制带宽，单位 Kbps。官方类型摘要给出的 AllowedValues 包括 `10240`、`20480`、`51200`、`102400`，并以 `10240 Kbps` 等于 `10 Mbps` 作为示例；完整档位与当前校验以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)为准。需要控制复制流量时再配置，未明确要求时不主动补齐。
- **恢复点目标**：`RPO` 单位秒，官方当前说明仅支持 `900`。需要调整恢复点目标前，先确认官方是否新增支持值。
- **购买时长**：官方摘录对 `Period` 给出的 AllowedValues 包括 `1`、`2`、`3`、`6`、`12`、`24`、`36`、`60` 作为常见时长；`PeriodUnit` 的 AllowedValues 仅见 `Month`，并标注默认 `Month`。摘录把 `Period` 的条件必填表述为 `ChargeType = PrePay`，而本资源 ROS 付费属性名是 `PaymentType`，且 `PaymentType` 枚举未给出：写付费配置前先查官方资源文档，不要凭字段名或 API/SDK 参数推断联动关系。
- **名称与描述**：`DiskReplicaPairName` 官方摘录为 2~128 个字符且须以字母开头；`Description` 为 2~256 个英文或中文字符并有起始限制。两项其余字符规则在摘录中截断，完整校验以官方资源定义为准。
- **治理属性**：`ResourceGroupId` 指定资源组；`Tags` 最多 20 项，列表项内部结构未在摘要中给出，如需填写先查官方 schema，确认 `Properties.Tags[n].<字段>` 的完整路径。
- **按需写入**：仅填写必填、条件必填或业务明确指定的属性，不为补全而写可选默认值。

## 容易踩什么坑

- 把 `DiskId` 当复制对 ID：`DiskId` 是生产主盘 ID，复制对 ID 是输出属性 `ReplicaPairId`。
- 以为资源会建盘：不会。主盘与备盘必须先行存在，缺盘时先准备盘资源或栈外资源。
- 地域与可用区互换：绑定 `SourceZoneId`、`DestinationRegionId`、`DestinationZoneId` 时逐项核对语义。
- 输出与输入混淆：`CreateTime` 与 `ReplicaPairId` 对本资源只是输出属性，不要写入 `Properties`。
- 证据不足时臆造：`PaymentType` 枚举、`Tags` 项结构先查官方定义。

## 官方来源

- `ALIYUN::EBS::DiskReplicaPair` 资源文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310
- 云盘容灾概述：https://help.aliyun.com/zh/ecs/user-guide/overview-8/
