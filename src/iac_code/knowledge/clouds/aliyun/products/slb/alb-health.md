# ALB 后端服务器组与健康检查

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。配置后端承载、组内健康检查，或多个服务器组复用同一检查策略时使用本页；实例前提见[实例与可用区规划](knowledge://clouds/aliyun/products/slb/alb-network.md)，监听与规则见[监听与转发](knowledge://clouds/aliyun/products/slb/alb-routing.md)。

## 服务器组选型（ALIYUN::ALB::ServerGroup）

服务器组承载后端服务器与健康检查配置，供监听默认动作和转发规则引用。必填 `ServerGroupName`（2–128 字符，以英文字母或汉字开头，可含数字、半角句号、下划线和短划线）与 `HealthCheckConfig`（其中布尔项 `HealthCheckEnabled` 必填）；Ref 返回 `ServerGroupId`。[ROS ALIYUN::ALB::ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)

- `ServerGroupType` 决定后端形态，常见取值 `Instance`（同 VPC 的 ECS 等实例）、`Ip`（IP 后端）、`Fc`（函数计算，后端协议仅 HTTP）。`Instance`/`Ip` 组应配置 `VpcId` 且与 ALB 实例同 VPC，只有该 VPC 下的服务器可加入组。
- 后端 `Protocol` 常见取值 HTTP、HTTPS、gRPC（当前实现也接受 `GRPC` 写法）。前后端协议须匹配：HTTP 组可接 HTTP/HTTPS/QUIC 监听；HTTPS 组接 HTTPS 监听；gRPC 组接 HTTPS/QUIC 监听。
- `Scheduler` 常见取值 `Wrr`、`Wlc`、`Sch`、`Uch`，完整枚举见官方定义；URL 一致性哈希需配套 `UchConfig`，其 `Type` 当前仅支持 `QueryString`。
- 后端成员由单独的 `ALIYUN::ALB::BackendServerAttachment` 绑定，可先建空组再挂成员；不要使用 CLB 的 `VServerGroupId` 或顶层 `BackendServerPort` 字段。
- 连接优雅中断 `ConnectionDrainConfig` 仅标准版与 WAF 增强版实例支持，基础版不支持；服务器类型与 IP 类型组支持，函数计算类型组不支持。选型时先确认实例版本。
- 会话保持是独立的 `StickySessionConfig`，不要与健康检查混淆：`StickySessionEnabled: true` 时必须指定 `StickySessionType`；`Insert` 模式配 `CookieTimeout`（1–86400 秒，默认 1000），`Server` 模式配 `Cookie`（1–200 字符，不能以 `$` 开头，不含逗号、分号和空格）。

## 组内健康检查（HealthCheckConfig）

- 端口字段全名 `HealthCheckConnectPort`（0–65535，默认 `0` 表示使用后端端口）；`HealthCheckPort` 不是它的别名，拼错会被 schema 拒绝。
- `HealthCheckProtocol` 常见取值 HTTP、HTTPS、TCP、gRPC，按后端协议选择，完整枚举见官方定义。HTTP 场景的 `HealthCheckPath` 为 1–80 字符、以 `/` 开头。
- `HealthCheckCodes` 在 HTTP 场景用 `http_2xx`、`http_3xx` 等类别值（常见示例），不能把 HTTP 类别规则推广到所有协议；gRPC 用其专用状态码取值，见官方定义。
- 数值约束：`HealthCheckInterval` 1–50 秒（默认 2），`HealthCheckTimeout` 1–300 秒（默认 5），`HealthyThreshold` 与 `UnhealthyThreshold` 均 2–10（默认 3）。`HealthCheckTimeout` 小于 `HealthCheckInterval` 时超时值不生效，实际以间隔值作为超时；排查“超时设置没效果”先核对这两个值。

## 复用检查策略（ALIYUN::ALB::HealthCheckTemplate）

多个服务器组共用同一健康检查策略时，用模板集中维护；单组一次性配置直接写组内 `HealthCheckConfig` 即可。[ROS ALIYUN::ALB::HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)

- 必填 `HealthCheckTemplateName`，2–128 字符。公开文档要求以大小写字母或中文开头，资源元数据摘录的开头字符集还含数字，两处不一致；严格校验以目标环境 schema 为准。`Fn::GetAtt` 取 `HealthCheckTemplateId`。
- `HealthCheckProtocol` 取 `HTTP`（默认）、`TCP`、`gRPC`，不含 `HTTPS`，与服务器组健康检查的协议集合不同，互相套用参数前按各自定义核对。
- `HealthCheckMethod` 取 `HEAD`、`GET`、`POST`，仅 HTTP/gRPC 检查生效：HTTP 默认 `HEAD`，gRPC 默认 `POST`；`GET` 响应报文超过 8 KB 会被截断，但不影响健康判定。
- `HealthCheckCodes` 仅 HTTP/gRPC 检查生效：HTTP 用 `http_2xx`（默认）、`http_3xx`、`http_4xx`、`http_5xx`；gRPC 状态码范围 0–99（默认 0），支持区间输入，最多 20 个范围值。
- `HealthCheckHost` 默认 `$SERVER_IP`（后端私网 IP），1–80 字符且至少含一个半角句号，仅 HTTP 检查生效，完整字符规则见官方定义；`HealthCheckPath` 1–80 字符、以 `/` 开头，仅 HTTP 检查生效。`HealthCheckHttpVersion` 取 `HTTP1.0`、`HTTP1.1`（默认 `HTTP1.1`）。
- 间隔、超时、健康/不健康阈值与检查端口的取值范围同上节服务器组健康检查。
- 公开 ROS `ServerGroup.HealthCheckConfig` 语法未列出模板引用字段；服务器组引用模板前，先用目标版本 `GetResourceType` 回读确认，不在本页推断字段名。

## 易错边界

- 模板的协议枚举（HTTP/TCP/gRPC）与组内健康检查的常见协议列表不同，不要互相套用。
- 健康检查位于服务器组或模板，不在监听上。
- 本页是常用字段摘要；未覆盖属性或校验报错时查官方资源定义或 ROS `GetResourceType`。
