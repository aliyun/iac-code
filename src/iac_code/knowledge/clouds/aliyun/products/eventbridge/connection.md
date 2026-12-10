# 连接配置选择与维护

`ALIYUN::EventBridge::Connection` 保存事件投递到外部目标时使用的网络与认证配置，本身不定义事件路由，可被 API 端点目标等下游能力复用。本页说明何时需要连接、复用还是同栈创建以及容易踩什么坑。返回[事件总线 EventBridge](knowledge://clouds/aliyun/products/eventbridge/eventbridge.md)。

## 何时采用

- 投递目标需要专用网络连通（例如跨账号、外部端点）或需要认证配置时创建连接；普通目标直接在规则目标中配置，不需要单独的连接资源。
- 连接适合集中维护网络与认证决策：下游资源只引用连接名，不在多个模板中复制同类网络或鉴权配置。
- 尚未确定外部目标是否需要专用网络或鉴权时，先确认目标接入要求，再决定是否创建连接。

## 网络与认证决策

- `Properties.ConnectionName` 必填，长度 2–127 字符；`Properties.Description` 可选，最长 255 字符，仅需要说明时写入。
- `Properties.NetworkParameters` 必填，是网络配置对象。其中 `NetworkType` 必填，常见取值为 `PublicNetwork`（公网）与 `PrivateNetwork`（私网）；选择私网/VPC 网络时 `VpcId`、`VswitcheId`、`SecurityGroupId` 为必填项，且依赖的网络资源须已存在或同栈先行创建。完整取值以[官方 Connection 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)为准。
- `Properties.AuthParameters` 可选，目标需要鉴权时启用。其结构包含 `AuthorizationType` 与可选的 `BasicAuthParameters`（用户名/密码）、`ApiKeyAuthParameters`（API 密钥名/密钥值）、`OauthParameters`（OAuth 授权端点、客户端参数等）认证块；常见认证类型为 `BASIC_AUTH`、`API_KEY_AUTH`、`OAUTH_AUTH`。选择哪种认证块取决于目标 API 的鉴权方式，完整字段结构以[官方 Connection 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)为准。
- 认证块中的 `Password`、`ApiKeyValue`、`ClientSecret` 等属于敏感值，优先由调用方参数传入，不在模板中固化明文；是否设置 `NoEcho` 按模板参数规范执行。
- `Fn::GetAtt` 可用输出：`AuthParameters`、`ConnectionName`、`CreateTime`、`Description`、`NetworkParameters`。输出中包含网络与认证对象，暴露到资源栈输出前应评估必要性。

## 复用还是同栈创建

- 复用已有连接：适合连接由平台或运维统一维护的场景。下游资源的 `ConnectionName` 直接填写已有连接名，长度仍为 2–127 字符；模板不重复创建 `Connection`，也不复制网络或认证配置。
- 同栈创建：适合连接随业务栈交付的场景。先声明 `Connection`，再声明引用它的下游资源；可用连接资源的 `ConnectionName` 输出建立隐式依赖，最短局部片段如下：

```json
"ConnectionName": { "Fn::GetAtt": ["<ConnectionLogicalId>", "ConnectionName"] }
```

- 若需要用 `Ref` 引用连接资源或依赖顺序不能由隐式引用表达，先核对官方资源返回值和通用 ROS 依赖写法，再选择引用方式。

## 容易踩的坑

- 在不需要专用网络或鉴权的场景额外创建连接，扩大敏感配置维护面。
- 私网网络缺 `VpcId`、`VswitcheId`、`SecurityGroupId`：官方资源定义说明选择 VPC 网络时这三项必填。
- `VswitcheId` 拼写容易写错：这是官方资源定义中的属性名，不要改成常见拼写 `VSwitchId`。
- 把控制台、API 或 SDK 的字段名直接搬到 ROS 层级；子结构未核实前先查官方资源定义。
- 认证与网络字段写错位置：网络与认证配置属于 `Connection`，不要复制到 `ApiDestination` 或 `Rule` 顶层。
- 下游引用时机错误：连接必须先于引用它的资源存在。
- 跨资源取输出：`AuthParameters` 等输出只能从连接资源获取，不能从规则或 API 端点目标资源获取。

## 官方依据

- [`ALIYUN::EventBridge::Connection` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)
- [EventBridge ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/eventbridge/)
