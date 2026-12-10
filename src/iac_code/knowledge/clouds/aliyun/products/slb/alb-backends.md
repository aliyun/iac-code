# ALB 服务器组与健康检查

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

每个承接流量的后端集合创建一个 `ALIYUN::ALB::ServerGroup`；监听默认转发与转发规则都指向服务器组（见[监听与转发](knowledge://clouds/aliyun/products/slb/alb-routing.md)）。可先创建空组；服务器成员不写在 ServerGroup 内，由 `ALIYUN::ALB::BackendServerAttachment` 添加：必填 `ServerGroupId` 与 `Servers`（最多 40 个），成员项必填 `ServerId`、`ServerType`（`Ecs`/`Eni`/`Eci`/`Ip`），`Port` 取值 1–65535，`Weight` 取值 0–100（默认 100），见[ROS BackendServerAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)。不要套用 CLB 的 `VServerGroupId`、`BackendServerPort` 顶层字段。

## 类型、协议与网络依赖

必填 Properties：`ServerGroupName`（2–128 个字符）、`HealthCheckConfig`（其中 `HealthCheckEnabled` 为必填布尔）。来源：[ROS ServerGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)。

- `ServerGroupType` 常见取值 `Instance`、`Ip`、`Fc`（函数计算）。`Instance`/`Ip` 型须配置 `VpcId` 且与 ALB 实例同 VPC；`Fc` 型后端协议仅 HTTP。完整枚举见官方属性表。
- 后端 `Protocol` 常见取值 `HTTP`、`HTTPS`、`gRPC`（`GRPC` 写法同样接受）。前后端适配：HTTP 后端可对应 HTTP/HTTPS/QUIC 前端；HTTPS 后端对应 HTTPS 前端；gRPC 后端对应 HTTPS/QUIC 前端。
- `Scheduler` 常见取值 `Wrr`、`Wlc`、`Sch`、`Uch`；`Uch`（URL 哈希）需配套 `UchConfig`。
- 会话保持开关的完整路径是 `StickySessionConfig.StickySessionEnabled`（布尔），位于嵌套 Map 内，不能提升为顶层属性。
- 连接优雅中断 `ConnectionDrainConfig` 仅标准版/WAF 增强版实例支持，且仅 `Instance`/`Ip` 类型组支持，`Fc` 类型不支持。
- 输出 `ServerGroupId`；`Ref` 返回服务器组 ID。

## 内联健康检查：HealthCheckConfig

健康检查全部写在 `Properties.HealthCheckConfig` 内，归属服务器组；ALB Listener 没有 CLB 式的 `HealthCheck` 字段。

- `HealthCheckProtocol` 接受 `HTTP`、`HTTPS`、`TCP`、`gRPC`/`GRPC`。HTTP 场景常用 `HealthCheckPath`（1–80 字符、以 `/` 开头）、`HealthCheckConnectPort`（0–65535，默认 0 表示使用后端服务器端口）、`HealthCheckCodes`（如 `http_2xx` 的类别字符串列表，常见示例，仅适用于 HTTP 类检查）；gRPC 检查使用其专用状态码字符串或区间，`http_2xx` 类取值不能推广到 TCP/gRPC。
- 数值范围：`HealthCheckInterval` 1–50 秒（默认 2）；`HealthCheckTimeout` 1–300 秒（默认 5），小于检查间隔时超时按间隔生效；`HealthyThreshold`/`UnhealthyThreshold` 2–10 次（默认 3）。属性名须写全，`Interval`/`Timeout` 不是别名。

## 健康检查模板：ALIYUN::ALB::HealthCheckTemplate

多个服务器组共用同一套检查参数时，用模板集中定义、统一维护；单组一次性配置直接写在组内 `HealthCheckConfig` 即可。[ROS HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)

- 必填 `HealthCheckTemplateName`（2–128 字符，完整命名规则见官方定义）。
- 常用可选属性（按官方 AllowedValues）：`HealthCheckProtocol`（`HTTP`/`TCP`/`gRPC`）、`HealthCheckMethod`（`HEAD`/`GET`/`POST`，默认 `HEAD`）、`HealthCheckHttpVersion`（`HTTP1.0`/`HTTP1.1`，默认 `HTTP1.1`）、`HealthCheckInterval`（1–50 秒，默认 2）、`HealthCheckConnectPort`（0–65535，默认 0 表示后端端口）、`HealthCheckPath`（1–80 字符、以 `/` 开头）、`HealthCheckCodes`（列表，最多 20 项）。
- 输出 `HealthCheckTemplateId`。
- 关键边界：ROS `ServerGroup` 属性表不含 `HealthCheckTemplateId`，模板不经服务器组属性引用。模板经 ALB API [ApplyHealthCheckTemplateToServerGroup](https://help.aliyun.com/zh/slb/application-load-balancer/developer-reference/api-alb-2020-06-16-applyhealthchecktemplatetoservergroup)（或控制台）应用到服务器组，应用后组的健康检查配置替换为模板配置；在 ROS 栈内同时声明两者不会自动建立关联。
- 模板资源的协议枚举与服务器组内联 `HealthCheckConfig` 不完全相同（模板 schema 未列 `HTTPS`），分别按各自资源定义核对。

## 易错边界

- 把健康检查或会话保持字段提升为顶层属性、或把健康检查配到 Listener 上，均不符合 ALB 资源结构。
- 未确证的属性先查目标版本官方 schema（如 ROS `GetResourceType`），不要凭 API/SDK 参数推断 ROS 属性层级。
