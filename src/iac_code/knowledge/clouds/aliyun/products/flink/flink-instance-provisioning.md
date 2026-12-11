# 创建实时计算Flink实例

`ALIYUN::Flink::Instance` 是实时计算Flink版的实例/工作空间载体，用于承载项目空间与实时作业。创建前需要确定网络、可用区、OSS 存储与付费方式；字段约束以[Instance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770)为准。

## 何时采用

- 需要新的工作空间承载实时作业，并希望由 ROS 管理创建和输出时，声明 Instance。
- 已有实例能满足需求且仅需新增项目空间时，不要重复创建 Instance；直接在 Namespace 中传入已有实例 ID。
- 创建前确认 VPC、交换机、可用区与 OSS Bucket 已就绪，或已在同一模板中规划配套资源。
- 需要按环境差异化部署时，先确定该环境的实例是否创建，再把 Instance 与对应输出绑定到同一条件；不要让输出引用未创建的实例。

## 依赖与输入

Instance 的必填属性为 `Bucket`、`ChargeType`、`InstanceName`、`VSwitchIds`、`VpcId`、`ZoneId`。

- **网络**：`VpcId` 为 VPC ID 字符串，`VSwitchIds` 为虚拟交换机 ID 列表，`ZoneId` 为实例可用区 ID。复用已有网络时由调用方经参数或显式值提供；同栈创建时，按 VPC/VSwitch 官方 schema 支持的引用表达式传递 ID 并体现创建顺序。`ZoneId` 与交换机所在可用区的匹配规则未在离线摘录中覆盖，部署前查询官方资源定义。
- **存储**：`Bucket` 为 OSS Bucket 名称字符串，不是 Bucket URL、对象路径或区域前缀。同栈创建 OSS Bucket 的资源类型为 `ALIYUN::OSS::Bucket`，先阅读[OSS Bucket](knowledge://clouds/aliyun/products/oss/oss.md)；复用已有 Bucket 时由调用方提供名称。
- **命名**：`InstanceName` 必须满足 `^[a-z][a-z0-9-]{1,60}`，即以小写字母开头，后接 1–60 个小写字母、数字或连字符，总长度 2–61。大写字母、下划线、数字开头或超长都不可用。
- **列表类型**：`VSwitchIds` 不能填单个交换机 ID 字符串或普通对象；由参数传入时，参数值需与 list 类型匹配（例如 JSON 数组），并整体引用。

## 付费与规格决策

- `ChargeType` 必填。官方摘录中的常见写法包括 `POST`、`PayAsYouGo`、`PostPaid` 与 `PRE`、`Subscription`、`PrePaid` 等，取值区分大小写；其中 `POST` 表示按量付费，`PRE` 表示包年包月。完整合法值以[Instance schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770)为准，不要自造列表外写法。
- 选择 `PRE` 类包年包月时，`Duration` 与 `ResourceSpec` 为条件必填；按量付费场景在摘录中未声明相同条件要求。
- `PricingCycle` 的常见写法为 `Month`、`Year`；`Duration` 的常见离散取值包括 1–9、12、24、36，不是连续区间。二者的组合边界在摘录中不完整，使用前查询官方资源定义，不要猜测范围。
- `AutoRenew` 仅在包年包月场景描述为 `true` 自动续费、`false` 手动续费。
- `ResourceSpec` 是 `Properties` 下的配置对象（map）；其子字段未在离线摘录中展开，使用前查询官方资源定义，不要按 API/SDK 参数名推断 ROS 层级。
- `PromotionCode` 与 `UsePromotionCode` 为可选促销字段；二者联动关系未在离线摘录中覆盖，使用前查询官方资源定义。

## 输出与后续引用

Instance 可用输出属性为 `InstanceId`、`OrderId`、`WorkspaceId`。同栈创建 Namespace 时，优先用 `InstanceId` 输出建立隐式依赖：

```json
{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
```

需要返回订单或工作空间标识时，只能引用 Instance 的 `OrderId` 或 `WorkspaceId`，不要把这些属性用于 Namespace。若用 `Ref` 引用已声明的实例资源，先确认该资源类型在官方 schema 中的返回值语义。

## 容易踩的坑

- 把 `VSwitchIds` 写成单个字符串，或把 Json 参数值写成对象而不是数组。
- 选择 `PRE` 时遗漏 `Duration` 或 `ResourceSpec`。
- 在 `Duration` 与 `PricingCycle` 组合不确定时直接猜测范围。
- 把 OSS Bucket URL、对象路径或区域前缀当作 `Bucket` 名称。
- 把 `ResourceSpec` 写成列表或字符串；它在 ROS `Properties` 下是 map。
- 用 API/SDK 响应字段名替代官方列出的 `Fn::GetAtt` 输出属性。

## 官方来源

- `ALIYUN::Flink::Instance` 资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770>
- 产品概述：<https://help.aliyun.com/zh/flink/realtime-flink/product-overview/what-is-alibaba-cloud-realtime-compute-for-apache-flink>
- 产品指南：<https://help.aliyun.com/zh/flink/>
