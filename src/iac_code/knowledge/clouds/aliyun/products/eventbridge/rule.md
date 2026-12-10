# 事件规则创建与投递

`ALIYUN::EventBridge::Rule` 是事件总线上的筛选与投递层：总线承载事件，规则按事件模式筛选，并把命中事件投递到目标。本页说明何时创建规则、依赖什么以及容易踩什么坑。返回[事件总线 EventBridge](knowledge://clouds/aliyun/products/eventbridge/eventbridge.md)。

## 何时采用

- 需要把总线上的事件按条件筛选并路由到一个或多个目标服务时创建规则；没有筛选或投递需求时不创建。
- 规则本身不创建事件总线，也不提供外部目标的网络连通或认证配置；这些前提分别由事件总线和[连接配置](knowledge://clouds/aliyun/products/eventbridge/connection.md)承担。
- 目标是外部 HTTP API 端点时，先准备连接和[API 端点目标](knowledge://clouds/aliyun/products/eventbridge/api-destination.md)，再按官方 Rule 目标结构接入。

## 总线依赖与复用决策

- 复用已有总线：`Properties.EventBusName` 填总线名称，通常由调用方通过 String 参数传入。模板生成前应确认总线在目标地域已存在；离线模板结构核对不能证明云端资源存在。
- 同栈创建总线：总线必须先于规则存在。若同一模板使用其他资源创建总线，先核实该资源的类型、返回值或输出属性，再用 `Ref`/`Fn::GetAtt` 引用建立隐式依赖；EventBridge 原生事件总线资源类型未在已核目录摘要中确认，需要时查[EventBridge ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/eventbridge/)。
- `Properties.RuleName` 指定规则名称；规则与其所在总线的对应关系由 `EventBusName` 决定，不能把总线名和规则名混用。两者的命名使用限制见官方 Rule 资源定义的“使用限制”说明。

## 事件筛选与目标

- `Properties.FilterPattern` 必填，为 JSON 格式事件模式，只决定哪些事件命中。官方资源定义给出支持的模式类型 `stringEqual` 与 `stringExpression`；每字段可包含的匹配值数量上限未在已核材料中完整给出，完整语法和限制以[官方 Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14)为准。
- `Properties.Targets` 必填，是长度 1–5 项的投递目标列表。官方 `Targets` 语法中每个目标项含必填的 `Type`（目标类型）、`Endpoint`（投递端点链接）、`Id`（自定义 TargetId）与 `ParamList`（事件传递参数），可选 `PushRetryStrategy`（推送重试策略）。
- `PushRetryStrategy` 取值：`BACKOFF_RETRY` 退避重试，重试 3 次；`EXPONENTIAL_DECAY_RETRY` 指数衰减重试，总计重试约 1 天。需要控制失败后的投递节奏时写入，未要求时不主动添加。
- `ParamList` 列表项含必填的 `Form`、`Value`、`ResourceKey` 与可选的 `Template`，用于事件参数转换；各字段完整含义见官方 Rule 资源定义。
- `Targets` 列表项引用 `Connection` 或 `ApiDestination` 的具体字段路径未在官方 `Targets` 语法中列出，写入前查官方定义；不要按 API/SDK 参数名或另一个产品的字段拼装层级。
- `Targets` 绑定参数时使用 `Json` 类型并保持列表结构；目标需要专用网络或鉴权时，先阅读[连接配置选择与维护](knowledge://clouds/aliyun/products/eventbridge/connection.md)决定复用还是同栈创建，目标不需要这些配置时不要默认创建连接。

## 状态与输出

- `Description` 可选，用于说明规则用途；`Status` 可选，用于控制启用或停用，取值 `ENABLE`（默认状态）与 `DISABLE`。设计需要明确状态时才写入，不主动补齐默认值。
- `Fn::GetAtt` 可用输出：`EventBusName`、`RuleARN`、`RuleName`。这些输出只属于 `Rule`，不能从 `Connection` 或 `ApiDestination` 获取。

## 容易踩的坑

- 总线不存在或 `EventBusName` 写错：规则无法创建或绑定到错误总线。
- 把筛选和投递混淆：`FilterPattern` 只筛选事件，投递对象与方式由 `Targets` 决定。
- 目标数量超限：`Targets` 至少 1 项、至多 5 项，超出时先调整目标设计。
- 目标项缺必填字段：`Type`、`Endpoint`、`Id`、`ParamList` 缺一不可；`PushRetryStrategy` 是可选项，不要当作必填补齐。
- 目标层级臆造：引用连接或 API 端点目标的路径未核实时，先查官方 Rule 资源定义再写模板。
- 跨资源取输出：`RuleARN` 只能从规则资源获取，参数名和伪参数不能作为 `Fn::GetAtt` 的资源。

## 官方依据

- [`ALIYUN::EventBridge::Rule` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14)
- [EventBridge ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/eventbridge/)
