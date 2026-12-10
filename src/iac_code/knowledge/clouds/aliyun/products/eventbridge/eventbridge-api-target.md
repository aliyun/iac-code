# 配置 EventBridge 外部 API 投递

[返回事件总线 EventBridge 主入口](knowledge://clouds/aliyun/products/eventbridge/eventbridge.md)

本专题说明 `ALIYUN::EventBridge::Connection` 与 `ALIYUN::EventBridge::ApiDestination` 的复用、同栈创建和配置边界；规则侧目标关联见[配置事件路由](knowledge://clouds/aliyun/products/eventbridge/eventbridge-routing.md)，产品操作见[管理连接配置和 API 端点](https://help.aliyun.com/zh/eventbridge/user-guide/manage-api-destinations)。

## 何时采用与依赖什么

向第三方 SaaS、自建系统等外部 HTTP API 投递事件时，Connection 负责网络与可选鉴权，ApiDestination 负责 API 接入点地址和请求方法，Rule 决定哪些事件进入该目标。依赖方向为 `Connection → ApiDestination → Rule.Targets`，三者不能相互替代。

- **复用已有资源**：已有 Connection 时，将已核实的名称传给 `ApiDestination.ConnectionName`，不重复创建同名连接。多个端点可复用一条同时满足其网络与鉴权要求的连接；需要不同网络边界或凭据时分别创建。已有 ApiDestination 是否可复用，还须核对端点、方法和连接是否满足当前需求，不能只看名称。
- **同栈创建**：连接需要与端点同一生命周期或统一参数化部署时，先声明 Connection，再把其官方 `ConnectionName` 输出传给 ApiDestination，以引用同时传递名称和建立依赖。不能仅凭模板中的排列顺序假定创建先后；引用无法表达的额外顺序再使用 `DependsOn`。
- **只创建连接或端点**：不会自动形成事件投递。需要由 Rule 触发 API 时，仍须按 [Rule 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule)配置 `Targets`，不能自行发明目标字段。

同栈传递连接名称的最短局部片段如下，占位符须替换为实际逻辑 ID：

```json
"ConnectionName": { "Fn::GetAtt": ["<Connection逻辑ID>", "ConnectionName"] }
```

## 配置 Connection 的网络与认证

依据 [Connection 官方 ROS 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)：

- `ConnectionName` 和 `NetworkParameters` 必填，名称长度为 2–127 个字符；`Description` 可选且最长 255 个字符。`ConnectionName` 创建后不可更新，更名应按替换资源评估对引用端点的影响；网络、认证和描述可更新。
- `NetworkParameters.NetworkType` 必填。公网常见示例使用 `NetworkType: PublicNetwork`；选择 VPC 时，`VpcId`、`VswitcheId`、`SecurityGroupId` 为必填。`VswitcheId` 是官方 ROS 属性拼写，不要自行改写；其他网络类型及完整条件以官方定义为准。
- `AuthParameters` 可选，只有目标 API 的认证方式需要时才配置。官方常见示例包括 `BASIC_AUTH`、`API_KEY_AUTH`、`OAUTH_AUTH`，分别搭配对应的认证参数对象；这些示例不是完整枚举，实际类型与条件必填字段以官方定义为准。ROS 允许省略鉴权配置，不表示目标 API 接受匿名请求。
- 密码、API Key、OAuth 客户端秘密等不要硬编码在知识示例、日志或 Outputs 中。调用方要求隐藏敏感参数回显时，可在参数定义中设置 `NoEcho: true`，但它不能替代目标端权限、网络安全或秘密管理。

## 配置 ApiDestination 的 HTTP API

依据 [ApiDestination 官方 ROS 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination)：

- `ApiDestinationName`、`ConnectionName`、`HttpApiParameters` 必填，两个名称均为 2–127 个字符；`Description` 可选且最长 255 个字符。`ApiDestinationName` 创建后不可更新。
- `HttpApiParameters.Endpoint` 和 `HttpApiParameters.Method` 均必填，`Endpoint` 最长 127 个字符。官方示例列出的常见方法包括 `GET`、`POST`、`HEAD`、`DELETE`、`PUT`、`PATCH`；完整取值以当前官方定义为准，不将示例当作校验白名单。
- ApiDestination 只保存 API 配置，网络与鉴权来自 `ConnectionName` 指向的 Connection。更换连接前，确认新连接同时满足目标 API 的网络和认证要求。
- `HttpApiParameters` 等 map 由调用方整体传入时可绑定 `Type: Json` 参数；敏感配置按安全要求设置 `NoEcho: true`，不要固化真实凭据。

## 输出与易错边界

Connection 支持通过 `Fn::GetAtt` 读取 `ConnectionName`、`AuthParameters`、`Description`、`NetworkParameters`、`CreateTime`；ApiDestination 支持读取 `ApiDestinationName`、`ConnectionName`、`HttpApiParameters`、`Description`、`CreateTime`。同名输出也必须从对应资源读取，尤其不要把认证或网络结构无条件输出到可能公开的位置。

不要把 Connection 的可选 `AuthParameters` 写成无条件必填，也不要把 ApiDestination 的名称或端点长度限制套到 Rule。模板校验通过不代表 HTTP 端点可访问、凭据有效、目标已授权或事件已成功投递；运行时排错见[事件路由专题](knowledge://clouds/aliyun/products/eventbridge/eventbridge-routing.md#独立校验与分层排查)。

`Connection`、`ApiDestination` 的 `Ref` 返回值未在随附摘要中核实；跨资源取值使用上述官方输出，需要其他引用方式时先查对应 [Connection](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection) 或 [ApiDestination](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination) 定义。
