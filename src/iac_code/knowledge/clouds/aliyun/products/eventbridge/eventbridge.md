# 事件总线 EventBridge

事件总线 EventBridge 是阿里云提供的全托管 Serverless 事件数据服务，以标准化 CloudEvents 1.0 协议在应用之间路由事件，用于构建松耦合、可扩展的事件驱动架构（[产品概述](https://help.aliyun.com/zh/eventbridge/product-overview/what-is-eventbridge)，[产品文档](https://help.aliyun.com/zh/eventbridge/)）。本页是 ROS 模板的产品入口，聚焦资源选型、依赖顺序和会影响模板结论的关键约束；字段级操作与易错边界放在同目录专题。

## 核心选型

- `ALIYUN::EventBridge::Rule`：事件规则，挂在指定事件总线上，用 `FilterPattern` 筛选事件并把命中事件投递到 `Targets`。需要按条件路由事件时选用；它不创建事件总线，也不承担外部目标的网络或认证配置。详见[事件规则创建与投递](knowledge://clouds/aliyun/products/eventbridge/rule.md)。
- `ALIYUN::EventBridge::Connection`：连接配置，为外部或跨账号投递目标集中承载网络与认证配置。目标不需要专用网络连通或鉴权时不创建，普通事件路由直接配置规则目标即可。详见[连接配置选择与维护](knowledge://clouds/aliyun/products/eventbridge/connection.md)。
- `ALIYUN::EventBridge::ApiDestination`：API 端点目标，保存投递到外部 HTTP API 的端点配置。仅当需要外部 HTTP 端点目标且已具备满足要求的连接时选用；网络与认证始终由所引用的 `Connection` 提供。详见[API 端点目标接入](knowledge://clouds/aliyun/products/eventbridge/api-destination.md)。

依赖顺序：先有事件总线，再创建引用它的 `Rule`；需要外部 HTTP 端点目标时，先创建或确认 `Connection`，再创建 `ApiDestination`。`Rule.Targets` 列表项引用 `Connection` 或 `ApiDestination` 的字段路径未在官方 Rule `Targets` 语法中列出，写入前查官方 Rule 资源定义，不要用 API/SDK 参数名推断 ROS 层级。

## 关键约束

- `Rule` 必填 `EventBusName`、`FilterPattern`、`RuleName`、`Targets`；`Targets` 是列表，长度为 1–5 项。
- `Connection` 必填 `ConnectionName`（2–127 字符）与 `NetworkParameters`；`AuthParameters` 可选。网络类型与认证方式的选择会改变必填子字段，判断见连接专题。
- `ApiDestination` 必填 `ApiDestinationName`、`ConnectionName` 与 `HttpApiParameters`；两个名称字段均为 2–127 字符，连接须已存在或同栈先行创建。
- `FilterPattern` 每字段匹配值上限、`Rule.Targets` 引用连接或端点目标的具体路径、各资源 `Ref` 返回值未在已核材料中完整给出；涉及这些内容时查对应官方资源定义，不把摘要片段当成完整枚举或校验白名单。

## 操作判断

- 复用已有总线或连接时，由调用方提供名称并确认目标地域资源已存在；同栈交付时先声明被依赖资源，再在下游使用官方 schema 已核实的 `Ref` 或 `Fn::GetAtt` 引用。`Connection` 的 `ConnectionName` 输出可用于下游 `ApiDestination` 建立隐式依赖。
- 网络与认证属于敏感配置，优先由调用方参数传入，不固化在模板明文中；是否隐藏参数值按模板参数规范执行。连接的 `AuthParameters`、`NetworkParameters` 输出可能包含敏感对象，暴露到资源栈输出前应评估必要性。
- 只有普通事件筛选和投递需求时，不要默认引入 `Connection` 或 `ApiDestination`；目标需要专用网络、鉴权或外部 HTTP 端点时再创建对应资源。

通用 ROS 条件、依赖与 Outputs 写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数元数据见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时先查[产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

- [EventBridge 产品概述](https://help.aliyun.com/zh/eventbridge/product-overview/what-is-eventbridge)
- [EventBridge 产品文档](https://help.aliyun.com/zh/eventbridge/)
- [EventBridge ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/eventbridge/)
- [`ALIYUN::EventBridge::Rule` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14)
- [`ALIYUN::EventBridge::Connection` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)
- [`ALIYUN::EventBridge::ApiDestination` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination)
