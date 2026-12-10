# 查询 ALB 可用区

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

本专题覆盖 `DATASOURCE::ALB::Zones` 的用途、输出与刷新判断；实例创建时如何使用可用区见 [创建 ALB 实例与后端服务器组](knowledge://clouds/aliyun/products/slb/alb-instance-servergroup.md)。

## 何时采用

- 创建 ALB 实例前查询目标地域的可用区清单，避免硬编码 `ZoneId`，并为多可用区容灾选择至少两个可用区。
- `ZoneMappings` 需要为每个可用区选择交换机，或不同环境需要不同地域与可用区时，先用数据源取清单再筛选。
- 数据源只读取 ALB 可用区数据，不创建 ALB 实例。需要按环境决定是否查询时，数据源资源和引用它的输出都可以挂 `Condition`。

## 字段与输出

- `DATASOURCE::ALB::Zones` 输出 `ZoneIds`（可用区 ID 列表）与 `Zones`（可用区详情列表）；`Zones` 至少包含 `ZoneId` 与 `LocalName`，完整结构以资源定义为准。[DATASOURCE::ALB::Zones 资源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
- `RefreshOptions` 控制资源栈更新时数据源的刷新策略，常见取值为 `Always`、`Never`。需要按栈控制或审计刷新行为时，用外部 String 参数传入；完整语义与版本差异以官方定义为准。
- 引用输出时使用 `Fn::GetAtt`，被取属性的目标必须是已声明的数据源资源。

## 操作判断

- 操作顺序：查询可用区 → 选择满足容灾与延迟要求的可用区 → 为每个可用区准备属于目标 VPC 的交换机 → 填入 `LoadBalancer.ZoneMappings`。
- 同栈查询适合可用区选择随栈交付、需要输出留痕的场景；跨栈复用查询结果时，应记录查询时间并确认地域未变化。
- 交换机必须属于目标 VPC 且位于对应可用区；数据源只返回可用区，不校验 VPC、交换机库存、配额或部署权限。

## 易错边界

- 不要用 ECS、NLB 或其他产品的可用区列表推断 ALB 支持；可用区能力随地域与版本变化。
- 查询结果是时点数据。创建实例前仍需核对交换机、库存、配额与目标地域 ALB 能力。
- `RefreshOptions` 只影响数据源刷新，不改变 ALB 实例的可用区或交换机配置。
