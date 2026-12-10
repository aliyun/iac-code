# 配置 ALB 健康检查

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

本专题覆盖 `ALIYUN::ALB::ServerGroup.Properties.HealthCheckConfig` 与 `ALIYUN::ALB::HealthCheckTemplate`；服务器组创建和成员绑定见 [创建 ALB 实例与后端服务器组](knowledge://clouds/aliyun/products/slb/alb-instance-servergroup.md)。

## 何时采用

- 单个或少量服务器组：直接在 `ServerGroup` 的 `HealthCheckConfig` 内联配置，链路最短，字段随服务器组交付。
- 多个服务器组需要统一检查策略、集中调整或沉淀为可复用配置：创建 `ALIYUN::ALB::HealthCheckTemplate`，用 `Fn::GetAtt` 取 `HealthCheckTemplateId`。模板与服务器组的绑定字段未在公开摘录中核对，使用前查目标版本 `ServerGroup` 与模板官方定义，不凭 `ApplyHealthCheckTemplateToServerGroup` API 名称推断 ROS 层级。
- 健康检查策略应与后端真实协议、端口和探测路径一致；通过探测只代表该检查项可用，不代表业务全链路可用。

## 服务器组内联检查

- `HealthCheckConfig.HealthCheckEnabled` 必填；其余检查字段都在 `HealthCheckConfig` 下，必须使用完整字段名，`Interval` 与 `Timeout` 不是别名。[ServerGroup 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- `HealthCheckConnectPort` 为 0–65535，默认 `0` 表示使用后端服务器端口；`HealthCheckInterval` 为 1–50 秒，默认 2 秒；`HealthCheckTimeout` 为 1–300 秒，默认 5 秒，小于间隔时按间隔生效。
- `HealthyThreshold` 与 `UnhealthyThreshold` 均为 2–10 次，默认 3 次。调大阈值可减少抖动误判，但会延长故障感知时间；调小则相反。
- `HealthCheckPath` 长度 1–80 且以 `/` 开头；`HealthCheckHost` 长度 1–80，`$SERVER_IP` 表示后端服务器私网 IP。两者主要用于 HTTP 检查，完整域名校验规则以官方定义为准。
- `HealthCheckProtocol` 常见示例为 `HTTP`（默认）、`TCP`、`gRPC`；`HealthCheckMethod` 常见示例为 `HEAD`（HTTP 默认）、`GET`、`POST`；`HealthCheckHttpVersion` 常见示例为 `HTTP1.0`、`HTTP1.1`。取值和协议适用条件以目标版本资源定义为准，不把 HTTP 字段推广到所有协议。

## 健康检查模板

- `ALIYUN::ALB::HealthCheckTemplate` 必填 `HealthCheckTemplateName`：长度 2–128，开头须为英文字母、数字或汉字；其余命名规则以资源定义为准。[HealthCheckTemplate 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)
- 模板字段直接位于 `Properties` 下，没有 `HealthCheckConfig` 嵌套，也没有 `HealthCheckEnabled` 开关；输出属性为 `HealthCheckTemplateId`。
- 模板还包含 `ResourceGroupId` 等可选字段。模板与服务器组内联配置使用同名健康检查字段，但层级不同；复用模板时先核对目标版本是否提供绑定字段及其更新语义。
- HTTP 检查的 `HealthCheckCodes` 使用 `http_2xx` 等类别，列表最多 20 项；gRPC 检查使用其专用状态码字符串或区间。不要把某一协议的状态码规则写成所有协议的校验白名单。

## 易错边界

- 健康检查归属服务器组或健康检查模板，不在监听；ALB 没有 CLB 式 Listener `HealthCheck` 字段。证书、转发和检查分别位于监听、监听/规则动作与服务器组。
- 探测端口、路径、域名与后端能力不匹配会造成持续不健康；业务接口返回慢或存在副作用时，应改用专用轻量探测路径，并让阈值与探测频率匹配故障恢复目标。
- 未覆盖字段、枚举或校验报错时，查目标版本官方资源 schema 或对应资源文档，不用相邻 API/SDK 字段推断 ROS 层级。
- 本页保留会改变配置结论的字段；未覆盖字段、完整枚举与版本差异以目标版本官方资源定义为准。
