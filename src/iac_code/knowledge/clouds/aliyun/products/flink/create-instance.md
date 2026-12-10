# 创建实例与工作空间

说明 `ALIYUN::Flink::Instance` 的采用时机、环境前提、付费与规格选择及易错边界。返回[实时计算Flink版](knowledge://clouds/aliyun/products/flink/flink.md)。

## 何时采用

需要新的 Flink 工作空间/实例承载项目空间与作业时创建；实例是后续 Namespace 与 Member 的上层载体。已有可用实例时不要重复创建，改为在 Namespace 中直接引用既有实例 ID（见[在实例内创建项目空间](knowledge://clouds/aliyun/products/flink/create-namespace.md)）；只需成员授权时也不必为本资源凑依赖（见[为项目空间添加成员](knowledge://clouds/aliyun/products/flink/add-member.md)）。

## 环境前提与输入

- 网络与可用区由调用方提供：`VpcId`（VPC ID）、`VSwitchIds`（交换机 ID 列表）、`ZoneId`（可用区 ID）均为必填。同栈创建网络时可引用已声明的 `ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 资源或参数，引用写法见[ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 存储由调用方提供：`Bucket` 为 OSS Bucket 名称，必填；`ALIYUN::OSS::Bucket` 的资源约束见[OSS Bucket](knowledge://clouds/aliyun/products/oss/oss.md)。
- 命名：`InstanceName` 必填，需满足 `^[a-z][a-z0-9-]{1,60}`（小写字母开头，总长 2–61，仅小写字母、数字与连字符）。
- 按环境差异化创建时可用 `Conditions`（例如用 `Fn::Equals` 比较参数与常量，并给资源与对应输出挂同一 `Condition`）；通用条件写法见 ROS 模板实践。

最短局部片段（占位符，非完整模板）：

```json
"<实例逻辑ID>": {
  "Type": "ALIYUN::Flink::Instance",
  "Properties": {
    "Bucket": "<OSS Bucket 名称>",
    "ChargeType": "<POST 或 PRE>",
    "InstanceName": "<实例名称>",
    "VSwitchIds": ["<交换机ID>"],
    "VpcId": "<VPC ID>",
    "ZoneId": "<可用区ID>"
  }
}
```

## 付费与规格决策

- `ChargeType` 必填且区分大小写，schema `AllowedValues` 为：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。其中 `POST` 为按量付费，`PRE` 为包年包月；其余取值也在 schema 接受范围内，但官方摘录未逐项说明其付费语义，需要明确语义时直接使用 `POST` 或 `PRE`。
- 配置为 `PRE` 时，`Duration` 与 `ResourceSpec` 必填；`POST` 按量付费无此条件要求。
- `Duration` 的 schema 合法值为离散集合 `[1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 24, 36]`，不是连续区间；其与 `PricingCycle` 的组合细分范围在官方摘录中不完整，以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770)为准。
- `PricingCycle` 仅支持按年、按月：`["Month", "Year", "month", "year"]`。
- `AutoRenew` 在包年包月场景生效：`true` 自动续费，`false` 手动续费。
- `ResourceSpec` 是配置对象（map）；`PRE` 时必填，子字段未在官方摘录中展开，使用前查询[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770)，不要凭 API/SDK 参数推断 ROS 层级。
- `PromotionCode` 与 `UsePromotionCode` 为可选优惠能力（`true` 使用、`false` 不使用）；二者的联动必填关系未在官方摘录中覆盖，以官方资源定义为准。

## 输出与下游引用

Instance 的输出属性为 `InstanceId`、`OrderId`、`WorkspaceId`：`InstanceId` 供 Namespace 的 `Properties.InstanceId` 引用；`WorkspaceId` 供 Member 的 `Properties.Workspace` 引用；`OrderId` 可作为订单标识输出。`Fn::GetAtt` 只能对已声明 Instance 取这三个属性。

## 操作判断

- 同栈创建多层资源时，Instance 先行；Namespace 与 Member 分别引用其输出属性建立隐式依赖。
- 复用已有实例时不在同模板重复声明 Instance，下层资源改由参数传入既有标识。
- `VSwitchIds` 是列表：可整体绑定 Json 类型参数经 `Ref` 传入，也可写列表字面量；不要传单个字符串或逗号拼接字符串。

## 易错边界

- 配置为 `PRE` 时漏配 `Duration` 与 `ResourceSpec` 是高频错误。
- `OrderId`、`WorkspaceId` 仅属于 Instance；Namespace 与 Member 没有这些输出属性。
- `ResourceSpec` 与 `VSwitchIds` 分别位于 `Properties` 下的对象与列表，层级与类型不要互换。
- 未确认字段（如 `ResourceSpec` 子字段、`Duration` 按 `PricingCycle` 的细分范围、`UsePromotionCode` 与 `PromotionCode` 的联动）以官方资源定义为准，不要推断。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770
