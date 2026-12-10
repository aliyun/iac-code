# 配置事件投递连接

事件投递目标需要专用网络连通或鉴权（如跨账号、外部服务）时，在 ROS 模板中先声明 `ALIYUN::EventBridge::Connection`，再在规则目标中关联。本专题整理连接字段要点、创建选择和易错边界；

## 何时采用

- 规则目标需要 `NetworkParameters` 指定的网络连通，或需要 `AuthParameters` 指定的认证配置。
- 普通投递不需要额外网络与认证配置时，不创建连接资源。
- 不要把 `Connection` 当作通用网络资源，用于与事件投递无关的场景。

## 字段要点

只保留影响设计、配置或排查结论的字段；完整属性与取值以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)为准。

- 必填：`ConnectionName`（string，长度 2–127 字符）、`NetworkParameters`（map，网络配置结构）。
- `NetworkParameters.NetworkType` 必填，取值 `PublicNetwork` 或 `PrivateNetwork`。
- 选择 `PrivateNetwork` 时，`VpcId`、`VswitcheId`、`SecurityGroupId` 为必填项；字段名以官方 schema 为准，尤其是 `VswitcheId` 的拼写。
- 可选 `AuthParameters`（map，认证结构，目标需要鉴权时启用）、`Description`（string，最长 255 字符）。
- `AuthParameters` 包含 `AuthorizationType` 与对应的认证参数结构；常见认证类型示例为 `BASIC_AUTH`、`API_KEY_AUTH`、`OAUTH_AUTH`，不要把示例当作完整枚举。
- 对应结构常见字段：`BasicAuthParameters` 使用 `Username`、`Password`；`ApiKeyAuthParameters` 使用 `ApiKeyName`、`ApiKeyValue`；`OauthParameters` 使用 `AuthorizationEndpoint`、`HttpMethod`、`ClientParameters`、`OauthHttpParameters`。完整子结构以官方 schema 为准。
- `Fn::GetAtt` 可用输出：`AuthParameters`、`ConnectionName`、`CreateTime`、`Description`、`NetworkParameters`。

## 创建选择与依赖

- 连接先于引用它的规则目标创建；连接与规则可同栈声明，规则 `Targets` 中按官方 schema 给出的字段关联。
- 复用已有连接时由调用方管理其生命周期；同栈创建时连接随模板资源统一管理。
- 选择公网目标时只需 `NetworkType: PublicNetwork`；选择私网目标时必须同时配置 VPC、交换机和安全组，不能只写网络类型。
- 认证参数属于敏感信息，优先由调用方通过参数传入并按需设置 `NoEcho: true`，资源属性用 `Ref` 引用，不在模板中固化明文。

## 易错边界

- `NetworkParameters`、`AuthParameters` 内部层级须按官方 schema 填写，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- `VswitcheId` 不是通用拼写习惯中的 `VSwitchId`，书写错误会导致配置无法按预期生效。
- 输出按需选择，避免不必要地返回 `AuthParameters` 等敏感配置。
- `CreateTime` 仅属于 `Connection`，不能从 `Rule` 获取；引用输出前按本专题清单核对。

## 官方资料

- [`ALIYUN::EventBridge::Connection` 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)
- [`ALIYUN::EventBridge::Connection` 英文 schema](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-eventbridge-connection)
