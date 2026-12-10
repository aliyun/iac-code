# ALB 后端与健康检查

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。本页用于决定 `ALIYUN::ALB::ServerGroup` 的后端类型、协议、调度与健康检查，并说明何时引入 `ALIYUN::ALB::HealthCheckTemplate`；监听与路由结构见 [ALB 监听与路由](knowledge://clouds/aliyun/products/slb/alb-listener-and-rule.md)。

## 服务器组类型与网络依赖

- `ALIYUN::ALB::ServerGroup` 创建后端服务器组，必填 `ServerGroupName`，并显式配置 `HealthCheckConfig.HealthCheckEnabled` 的布尔值。
- `ServerGroupType` 常用 `Instance`、`Ip`、`Fc`。同 VPC ECS 后端通常用 `Instance`；指定 IP 后端用 `Ip`；函数计算后端用 `Fc`，且其后端协议仅支持 HTTP。跨 VPC 或函数计算场景先核对网络授权与官方完整约束。
- `VpcId` 用于 `Instance` 或 `Ip` 类型服务器组，常规拓扑中应与 ALB 实例保持在同一 VPC。复用已有服务器组时，同样核对 VPC 与协议兼容性。
- 服务器组不内嵌后端成员；实例后端由 [ALB 后端绑定资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment) `ALIYUN::ALB::BackendServerAttachment` 绑定，绑定资源通过 `ServerGroupId` 指向服务器组并在 `Servers` 中填写成员与端口。允许先创建空组，再挂载监听与成员。
- 不要使用 CLB 的 `VServerGroupId` 或顶层 `BackendServerPort` 字段。

## 前后端协议与调度

| 后端协议 | 可用前端协议 |
| --- | --- |
| HTTP | HTTP、HTTPS、QUIC |
| HTTPS | HTTPS |
| gRPC | HTTPS、QUIC |

- `Protocol` 常用 `HTTP`、`HTTPS`、`gRPC`，当前实现也接受 `GRPC` 写法，同一模板内应统一大小写。按后端真实服务能力选择，而不是照抄前端监听协议；需要 TLS 到后端时选 `HTTPS`，需要 gRPC 时确认监听侧已启用 HTTP 2.0。字段与协议兼容性见 [ROS ALB ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)。
- `Scheduler` 常用 `Wrr`、`Wlc`、`Sch`、`Uch`：需要权重分配用 `Wrr`，连接均衡用 `Wlc`，源或用户保持语义不同，选择前核对目标协议支持情况。
- `StickySessionConfig` 与 `HealthCheckConfig` 是不同嵌套结构；会话保持不能写入健康检查对象。

## 内联健康检查或复用模板

- 健康检查写在 `ServerGroup.Properties.HealthCheckConfig`，不在 Listener 上。启用时至少显式声明 `HealthCheckEnabled: true`。
- `HealthCheckProtocol` 常用 `HTTP`、`HTTPS`、`TCP`、`gRPC`，大小写别名以目标 schema 为准。HTTP/HTTPS 检查可配置以 `/` 开头的 `HealthCheckPath`，并按需配置 `HealthCheckHost`、`HealthCheckHttpVersion`（`HTTP1.0`、`HTTP1.1`）与 `HealthCheckMethod`（常见示例 `HEAD`、`GET`、`POST`）。
- `HealthCheckConnectPort` 为 0–65535 的整数，`0` 表示使用后端端口；字段名不是 `HealthCheckPort`。`HealthCheckInterval` 为 1–50 秒，`HealthCheckTimeout` 为 1–300 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 均为 2–10。
- `HealthCheckCodes` 在 HTTP 检查中使用 `http_2xx` 等状态码类别，不能推广到 TCP 或 gRPC。
- 多套服务器组需要统一检查口径时，可评估 `ALIYUN::ALB::HealthCheckTemplate`：`HealthCheckTemplateName` 为必填，常见长度约束为 2–128 个字符，输出 `HealthCheckTemplateId`。单组或需要差异化配置时直接写内联 `HealthCheckConfig`。模板与服务器组的关联方式及条件必填项见 [ROS ALB HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)，未核对前不要从字段名推断绑定关系。

## 复用已有资源或同栈创建

- 复用已有服务器组：把服务器组 ID 作为参数传入监听或规则的 `ServerGroupId`，同栈只创建监听与规则。
- 同栈创建服务器组：监听默认转发或规则动作通过 `Ref` 引用 `ServerGroupId`，使依赖随引用建立；需要额外顺序时再使用 `DependsOn`。
- 复用健康检查模板：先核对模板 ID、检查协议与后端协议是否兼容；未在目标 schema 中核对的关联字段不要直接套用。
- 空服务器组适合先建立转发拓扑再绑定成员，但上线前仍须确认健康检查会按预期失败或恢复。

## 易错边界

- 不要把 `Interval`、`Timeout`、`HealthCheckPort` 当作 ALB 字段别名；使用 `HealthCheckInterval`、`HealthCheckTimeout`、`HealthCheckConnectPort` 完整属性名。
- 不要把监听协议直接当作后端协议。前端为 HTTPS 不代表后端必须为 HTTPS；后端选择以真实服务能力为准。
- 前后端协议不兼容会导致转发不可用，创建前先对照适配关系。

官方定义见 [ROS ALB ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)、[ROS ALB BackendServerAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment) 与 [ROS ALB HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)。
