# API 端点目标接入

`ALIYUN::EventBridge::ApiDestination` 保存把事件投递到外部 HTTP API 所需的端点配置；网络与认证由所引用的连接配置提供，本资源不包含网络或认证字段。本页说明何时采用、依赖什么以及容易踩什么坑。返回[事件总线 EventBridge](knowledge://clouds/aliyun/products/eventbridge/eventbridge.md)。

## 何时采用

- 事件需要投递到外部 HTTP API，且已有一条满足网络与认证要求的 `ALIYUN::EventBridge::Connection` 时创建 API 端点目标。
- 不需要 HTTP 端点配置，或目标由其他规则目标类型承接时，不创建本资源；是否作为 `Rule.Targets` 引用按[事件规则创建与投递](knowledge://clouds/aliyun/products/eventbridge/rule.md)的官方目标结构核对。

## 依赖与创建顺序

- 必须引用一条 `ALIYUN::EventBridge::Connection`：`Properties.ConnectionName` 长度为 2–127 字符，指向已存在连接或同栈先行创建的连接资源。
- 复用已有连接时，`ConnectionName` 通常由调用方 String 参数传入；同栈创建时先声明 `Connection`，再引用其 `ConnectionName` 输出形成隐式依赖。连接复用与同栈创建的选择见[连接配置选择与维护](knowledge://clouds/aliyun/products/eventbridge/connection.md)。
- 网络与认证集中维护在连接中；`ApiDestination` 不包含 `NetworkParameters` 或 `AuthParameters`，不要把这类字段复制到端点目标资源。

## 端点配置判断

- `Properties.ApiDestinationName` 必填，长度 2–127 字符，用于标识 API 端点目标。
- `Properties.HttpApiParameters` 必填，结构为 `Endpoint` 与 `Method` 两个字段。`Endpoint` 必填，是 API 接入地址，最多 127 字符；`Method` 必填，摘录中可见常见取值示例 `GET`、`POST`、`HEAD`、`DELETE`、`PUT`、`PATCH`，完整取值以[官方 ApiDestination 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination)为准。
- `HttpApiParameters` 是 map，可整体绑定 `Json` 参数，由调用方提供包含 `Endpoint` 和 `Method` 的对象；不要把端点与方法拆到不存在的顶层属性。
- `Properties.Description` 可选，不超过 255 字符，仅需要说明时写入。
- `Fn::GetAtt` 可用输出：`ApiDestinationName`、`ConnectionName`、`CreateTime`、`Description`、`HttpApiParameters`。

## 容易踩的坑

- 把网络或认证字段写在 `ApiDestination` 上：应配置在所引用的 `Connection`。
- `Endpoint` 超过 127 字符：先调整端点地址、网关路径或路由设计，再写入模板。
- 引用不存在的连接：连接须已存在或同栈先行创建。
- 同名输出跨资源混用：`ConnectionName` 在连接与 API 端点目标资源上均有同名输出，但 `Fn::GetAtt` 首元素必须是对应已声明资源的逻辑 ID。
- 目标接入字段未核实：`Rule.Targets` 引用 API 端点目标的具体路径以官方 Rule 资源定义为准，不要按 API/SDK 字段拼装。

## 官方依据

- [`ALIYUN::EventBridge::ApiDestination` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination)
- [`ALIYUN::EventBridge::Connection` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection)
- [EventBridge ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/eventbridge/)
