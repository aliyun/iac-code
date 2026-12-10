# 事件总线 EventBridge

事件总线 EventBridge 是阿里云全托管 Serverless 事件数据服务，以 CloudEvents 1.0 连接阿里云服务、自定义应用和 SaaS，通过事件过滤、转换与路由构建松耦合、可扩展的事件驱动架构。需要多来源到多目标分发时使用事件总线；持续采集、点对点高吞吐传输对应事件流，持久化存储与历史事件查询分析对应事件仓，三者可以组合使用。[产品概述](https://help.aliyun.com/zh/eventbridge/product-overview/what-is-eventbridge)

## 核心选型与资源关系

- **筛选并路由事件：`ALIYUN::EventBridge::Rule`**。在 `EventBusName` 指定的总线上按 `FilterPattern` 匹配事件，并通过 `Targets` 投递。总线须已存在或在同栈先行创建；只有规则需求且不调用下述外部 HTTP API 时，不必创建 Connection 或 ApiDestination。配置、更新与排错见[配置事件路由](knowledge://clouds/aliyun/products/eventbridge/eventbridge-routing.md)，字段以 [Rule 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule)为准。
- **提供外部 API 的网络与可选鉴权：`ALIYUN::EventBridge::Connection`**。`NetworkParameters` 必填，`AuthParameters` 是否配置取决于目标 API 的认证要求。Connection 不是 Rule 的顶层属性，也不是所有规则的通用前置资源。复用条件与网络配置见[配置外部 API 投递](knowledge://clouds/aliyun/products/eventbridge/eventbridge-api-target.md)，字段以 [Connection 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)为准。
- **描述外部 HTTP API 目标：`ALIYUN::EventBridge::ApiDestination`**。保存 API 端点与请求方法，其 `ConnectionName` 必须指向已有或同栈先行创建的 Connection，网络和鉴权由该连接提供；端点创建后仍须在 Rule 的 `Targets` 中配置相应目标。配置与复用判断见[配置外部 API 投递](knowledge://clouds/aliyun/products/eventbridge/eventbridge-api-target.md)，字段以 [ApiDestination 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination)为准。

外部 HTTP API 的依赖方向为 `Connection → ApiDestination → Rule.Targets`。仅创建 Connection 或 ApiDestination 不会形成规则投递；三类资源的字段不能相互替代，目标项结构以 Rule 官方定义为准。普通云服务目标无需额外创建连接或端点。

## 关键约束与操作判断

- **复用与同栈创建**：复用总线或 Connection 时传入已核实的名称，并确认其配置满足当前需求；同栈创建时按资源官方支持的输出传递名称并建立依赖，引用无法表达的顺序再使用 `DependsOn`。只有相同名称字面值不会创建依赖，也不能凭资源在模板中的排列顺序推断创建先后。
- **结构化参数**：`FilterPattern`、`Targets`、`NetworkParameters`、`AuthParameters`、`HttpApiParameters` 通过参数整体传入时使用 `Type: Json`。敏感值不要硬编码或写入 Outputs；需要隐藏参数回显时使用 `NoEcho: true`，但它不能替代权限、网络安全或秘密管理。
- **字段与输出边界**：嵌套结构或取值未确定时，按准确 ROS 类型查询 `GetResourceType` 和对应官方文档，不从 API/SDK 字段或局部示例猜测 ROS 层级、完整枚举及 `Ref` 返回值。`Fn::GetAtt` 的属性必须属于首元素指定的资源。
- **校验与运行状态**：独立模板校验和沿事件链路排查的方法见[事件路由专题](knowledge://clouds/aliyun/products/eventbridge/eventbridge-routing.md#独立校验与分层排查)。模板校验通过不代表已有资源、权限、网络连通、凭据或运行时投递已验证。

## 通用模板导航

条件创建、输出条件和资源引用见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数元数据见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；产品归属不明时查[产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)。
