# 创建事件规则路由事件

需要在事件总线上按事件模式筛选事件并投递到目标服务时，在 ROS 模板中声明 `ALIYUN::EventBridge::Rule`。本专题整理规则字段要点、事件总线与连接的依赖选择和易错边界；

## 何时采用

- 已有或计划同栈创建事件总线，需要按 `FilterPattern` 定义的事件模式匹配事件，并将命中事件投递到 `Targets` 指定的一个或多个目标。
- 只调整规则描述或启停状态时，可仅维护规则本身；规则必须归属某个事件总线，总线不由本资源创建。
- 只需要连接配置而不创建规则时，先按目标类型确认连接的官方引用方式；不要把 `Connection` 当成 `Rule` 的必选前置。

## 字段要点

只保留影响设计、配置或排查结论的字段；完整属性与取值以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14)为准。

- 必填：`EventBusName`（事件总线名称）、`RuleName`（规则名称）、`FilterPattern`（map，JSON 事件模式）、`Targets`（list，长度 1–5）。
- `FilterPattern` 常见模式类型包括 `stringEqual`、`stringExpression`；官方 schema 说明每个字段最多包含 5 个值。不要把摘录当作完整枚举或校验白名单。
- `Targets` 列表项必填 `Type`（目标类型）、`Endpoint`（投递端点）、`Id`（自定义 TargetId）、`ParamList`（事件传递参数）。
- `ParamList` 列表项必填 `Form`、`Value`、`ResourceKey`；`Template` 为可选模板样式，配合完成事件转换。
- `PushRetryStrategy` 可选，仅在需要控制投递重试时填写；常见取值为 `BACKOFF_RETRY`、`EXPONENTIAL_DECAY_RETRY`，完整语义见官方 schema。
- 可选 `Description`、`Status`；`Status` 常见取值为 `ENABLE`（默认启用状态）、`DISABLE`。未明确要求时不显式写入默认值。
- `Fn::GetAtt` 可用输出：`EventBusName`、`RuleARN`、`RuleName`。

## 依赖与创建选择

- 复用已有总线：`EventBusName` 由参数传入名称字符串，规则不管理总线生命周期。
- 总线与规则同栈创建：`EventBusName` 用 `Ref` 引用总线资源，让依赖显式可见；事件总线资源类型与属性不在本专题内，按官方资源目录核对后再写。
- 目标需要网络或鉴权配置：先创建 `ALIYUN::EventBridge::Connection`，再在本规则的 `Targets` 中关联；关联字段路径以官方 schema 为准，不凭 API/SDK 参数推断。
- 普通公网目标且无鉴权需求：不额外创建连接资源，避免把连接当作通用网络资源复用。

## 易错边界

- `Targets` 长度必须为 1–5；列表项和 `ParamList` 的字段是嵌套结构，不要按 API 字段名推断 ROS 层级。
- `FilterPattern` 在 ROS schema 中是 map，不是 API 文档中的普通字符串；绑定为参数时应使用 `Type: Json`。
- `RuleARN` 仅属于 `Rule`，不能从 `Connection` 获取；引用输出前按本专题清单核对。
- 规则启用状态默认为 `ENABLE`；仅在业务明确要求启用或停用时才写 `Status`。

## 官方资料

- [`ALIYUN::EventBridge::Rule` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14)
- [`ALIYUN::EventBridge::Rule` 英文 schema](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-eventbridge-rule)
- [`FilterPattern` 模式与每个 field 的 expression 数量说明](https://help.aliyun.com/zh/eventbridge/developer-reference/api-eventbridge-2020-04-01-updaterule)
