# ALB 后端与健康检查

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 同栈建组：创建 `ALIYUN::ALB::ServerGroup`，监听和规则用 `Ref` / `Fn::GetAtt` 引用组 ID。
- 复用已有组：不建组资源，监听默认动作或规则动作里填入参数传入的 `ServerGroupId`。
- 健康检查参数需要集中管理或单独交付：创建 `ALIYUN::ALB::HealthCheckTemplate`；同栈服务器组仍要在自己的 `HealthCheckConfig` 内写检查参数。

## 服务器组的依赖与选择

- 官方属性表中必填 `ServerGroupName` 和 `HealthCheckConfig`，其中 `HealthCheckConfig.HealthCheckEnabled`（布尔）必填。
- `ServerGroupType` 取 `Instance`、`Ip`、`Fc`：实例和 IP 类型需配置 `VpcId` 并与 ALB 实例同 VPC；函数计算类型不需要 VPC，后端协议只支持 HTTP。
- `Protocol` 常见取值 `HTTP`、`HTTPS`、`gRPC`（已核对的实现也接受 `GRPC` 写法）。前后端协议要匹配：官方监听文档给出 HTTP 监听可接 HTTP/HTTPS 后端，HTTPS 监听可接 HTTP/HTTPS/gRPC 后端（gRPC 需开启 HTTP2），QUIC 监听仅接 HTTP 后端（[创建和管理ALB监听](https://help.aliyun.com/zh/slb/application-load-balancer/create-and-manage-listeners)）；ROS 侧校验以目标版本资源定义为准。
- `Scheduler` 常见取值 `Wrr`、`Wlc`、`Sch`、`Uch`，完整定义见官方资源页。
- 会话保持写在 `StickySessionConfig`（`StickySessionEnabled` 为布尔开关），与健康检查是两套不同的嵌套结构，不要混填。
- 连接优雅中断 `ConnectionDrainConfig` 仅标准版和 WAF 增强版实例支持，基础版不支持；函数计算类型的组也不支持。实例版本选型会直接决定这里能不能开。
- 后端成员不在 `ServerGroup` 内声明，由 [ALIYUN::ALB::BackendServerAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment) 向组内添加，单次最多指定 40 台服务器；不要套用 CLB 的 `VServerGroupId`、`BackendServerPort` 顶层字段。
- `Ref` 返回 `ServerGroupId`。

## HealthCheckConfig 的取值边界

- `HealthCheckProtocol` 常见示例 `HTTP`、`TCP`、`gRPC`，完整枚举以官方定义为准；产品侧健康检查另支持 HTTPS（[配置和管理健康检查](https://help.aliyun.com/zh/slb/application-load-balancer/alb-health-check)），ROS 资源是否接受以目标 schema 为准。
- `HealthCheckPath` 以 `/` 开头，长度 1~80 个字符；`HealthCheckHost` 默认 `$SERVER_IP`，也可指定后端私网域名。
- `HealthCheckConnectPort` 为 0~65535 的整数，`0`（默认）表示使用后端服务器端口。
- `HealthCheckInterval` 1~50 秒，默认 2 秒；`HealthCheckTimeout` 1~300 秒，默认 5 秒，且小于检查间隔时超时时间按间隔计。字段名要写全，`Interval`、`Timeout` 不是别名。
- `HealthyThreshold`、`UnhealthyThreshold` 均为 2~10 次，默认 3 次。
- `HealthCheckMethod` 取 `HEAD`（默认）、`GET`、`POST`，仅对 HTTP/HTTPS 健康检查和 gRPC 监听生效，gRPC 监听默认 `POST`。
- `HealthCheckCodes` 在 HTTP 场景是 `http_2xx` 等类别列表，gRPC 健康检查用专用状态码或区间，不要把 HTTP 的类别规则推广到其他协议。
- 健康检查属于服务器组，不属于监听；ALB 没有 CLB 风格的顶层 `HealthCheck` 字段，也不要搬用 NLB 的 `HealthCheckType`、`HealthCheckUrl`、`HealthCheckDomain` 字段名。

## 健康检查模板与内联配置怎么选

- `ALIYUN::ALB::HealthCheckTemplate` 单独维护一套可复用的检查参数，必填 `HealthCheckTemplateName`：长度 2~128 个字符，官方摘录要求以字母、数字或汉字开头，完整命名规则见官方资源页。
- 模板内可配置：`HealthCheckProtocol`（`HTTP`/`TCP`/`gRPC`，默认 `HTTP`）、`HealthCheckMethod`（`HEAD`/`GET`/`POST`，默认 `HEAD`）、`HealthCheckHttpVersion`（`HTTP1.0`/`HTTP1.1`，默认 `HTTP1.1`）、`HealthCheckPath`（1~80 字符、以 `/` 开头）、`HealthCheckHost`（`$SERVER_IP` 表示后端私网 IP）、`HealthCheckConnectPort`（0~65535，默认 0）、`HealthCheckInterval`（1~50 秒，默认 2）、`HealthCheckCodes`（HTTP 场景为 `http_2xx` 等类别，gRPC 用 0~99 的状态码或区间，最多 20 个范围值）；超时、阈值等其余字段的取值范围以官方资源定义为准。
- 模板输出 `HealthCheckTemplateId`。公开 ROS `ServerGroup` 属性表只有 `HealthCheckConfig`，没有模板挂接字段，栈内健康检查仍写在组内；产品侧经控制台或 [ApplyHealthCheckTemplateToServerGroup](https://help.aliyun.com/zh/slb/application-load-balancer/developer-reference/api-alb-2020-06-16-applyhealthchecktemplatetoservergroup) API 把模板应用到服务器组，应用后组的健康检查配置改为模板值。需要在栈内挂接时先用目标环境 `GetResourceType` 确认字段是否存在。
- 需要多个组共用同一套检查参数时，把取值集中到一处参数或模板再分别填入各组，避免多份手抄产生漂移。

## 来源

- [ALIYUN::ALB::ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- [ALIYUN::ALB::HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)
- [ALIYUN::ALB::BackendServerAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)
- [创建和管理ALB监听](https://help.aliyun.com/zh/slb/application-load-balancer/create-and-manage-listeners)
- [ApplyHealthCheckTemplateToServerGroup](https://help.aliyun.com/zh/slb/application-load-balancer/developer-reference/api-alb-2020-06-16-applyhealthchecktemplatetoservergroup)
- [配置和管理健康检查](https://help.aliyun.com/zh/slb/application-load-balancer/alb-health-check)
