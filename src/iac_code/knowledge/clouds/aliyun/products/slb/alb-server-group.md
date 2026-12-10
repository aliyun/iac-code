# 管理 ALB 服务器组、成员与健康检查

[返回主参考](knowledge://clouds/aliyun/products/slb/slb.md)

服务器组决定 ALB 转发到哪类后端、使用什么协议、调度和健康检查策略；成员挂载与健康检查模板是独立的运维决策。先设计服务器组，再让 Listener 或 Rule 指向该组。

## 何时创建、复用或挂载后端

- 同栈交付后端拓扑、协议与健康检查时，新建 `ALIYUN::ALB::ServerGroup`；监听或规则要指向其他栈维护的稳定组时，通过参数传入已有 `ServerGroupId`，不要重复创建同名组。
- `ServerGroupName` 必填，长度为 2~128 个字符；`HealthCheckConfig` 必填，其中 `HealthCheckEnabled` 为布尔值。可以先创建空组；同栈监听或规则通过 `Ref` 或 `Fn::GetAtt` 取 `ServerGroupId` 引用。
- 组的业务配置稳定而成员经常增减时，用 `ALIYUN::ALB::BackendServerAttachment` 挂载成员，便于调整成员而不重写服务器组。它依赖 `ServerGroupId` 与 `Servers`，不是新建服务器组的替代品；当前资源定义中 `ServerGroupId` 不支持更新，更换目标组需要替换该绑定资源。
- `Servers` 每次最多 40 项。`ServerType` 常见示例包括 `Ecs`、`Eni`、`Eci`、`Ip`，`ServerId` 相应填写实例 ID、弹性网卡 ID、ECI 实例 ID 或 IP 地址；ENI 多 IP 场景另用 `ServerIp`。成员 `Port` 为 1~65535，`Weight` 为 0~100，默认 100。[BackendServerAttachment 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)

## 类型、协议与网络选择

- `ServerGroupType` 常见示例包括 `Instance`、`Ip`、`Fc`。ECS、ENI 等实例型后端用 `Instance`；直接指定地址用 `Ip`；函数计算后端用 `Fc`，其后端协议仅支持 HTTP。
- `Instance` 与 `Ip` 类型服务器组应配置 `VpcId`，并与 ALB 实例处于同一 VPC；跨 VPC 或函数计算场景先核对对应官方 schema 与网络前提。
- 后端 `Protocol` 常见示例包括 `HTTP`、`HTTPS`、`gRPC`、`GRPC`，需与监听匹配：HTTP 后端可接收 HTTP、HTTPS、QUIC 流量；HTTPS 后端对接 HTTPS；gRPC 后端对接 HTTPS 或 QUIC。
- 调度算法 `Scheduler` 常见示例包括 `Wrr`、`Wlc`、`Sch`、`Uch`；粘性会话是独立的 `StickySessionConfig`，不要与 `HealthCheckConfig` 混写。[ServerGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)

## 健康检查与模板复用

- 健康检查写在 `ServerGroup.Properties.HealthCheckConfig`，不在 Listener 中。开启时至少写 `HealthCheckEnabled: true`，再按协议选择检查协议、路径、端口、超时和阈值。
- 使用完整字段名：`HealthCheckProtocol`、`HealthCheckPath`、`HealthCheckConnectPort`、`HealthCheckInterval`、`HealthCheckTimeout`、`HealthCheckCodes`、`HealthyThreshold`、`UnhealthyThreshold`。端口为 0~65535，`0` 表示使用后端端口；间隔为 1~50 秒，超时为 1~300 秒，健康与不健康阈值均为 2~10 次。
- HTTP/HTTPS 检查的 `HealthCheckPath` 长度为 1~80 字符且以 `/` 开头；`HealthCheckCodes` 是状态码类别列表，最多 20 项，常见示例为 `http_2xx`，不能把 HTTP 类别规则推广到 gRPC 或 TCP。
- 多个服务器组需要一致的健康检查参数时，创建 `ALIYUN::ALB::HealthCheckTemplate`；单个组有特殊要求时，直接在 `HealthCheckConfig` 内联声明更直观。模板 `HealthCheckTemplateName` 必填且长度为 2~128 个字符，`Fn::GetAtt` 取 `HealthCheckTemplateId`；检查协议常见取值为 `HTTP`、`TCP`、`gRPC`，方法常见取值为 `HEAD`、`GET`、`POST`，gRPC 使用专用状态码而不是 HTTP 类别。
- ROS 声明模板不会自动绑定服务器组；需要通过 ALB 控制台健康检查页面或 `ApplyHealthCheckTemplateToServerGroup` API 应用，应用后服务器组健康检查会改为模板值。[健康检查模板](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3) · [模板操作](https://help.aliyun.com/zh/slb/application-load-balancer/alb-health-check) · [ApplyHealthCheckTemplateToServerGroup](https://help.aliyun.com/zh/slb/application-load-balancer/developer-reference/api-alb-2020-06-16-applyhealthchecktemplatetoservergroup)
- 基础版实例不支持 HTTPS 健康检查协议；需要该协议时选择标准版或 WAF 增强版，实例版本选择见[创建 ALB 实例并规划可用区](knowledge://clouds/aliyun/products/slb/alb-instance-network.md)。

## 易错边界

- 不要在 `ServerGroup` 或 `Listener` 中直接写后端服务器；成员由 `ALIYUN::ALB::BackendServerAttachment` 单独挂载。
- 不要使用 CLB 的 `VServerGroupId` 或顶层 `BackendServerPort`；ALB 健康检查端口字段名是 `HealthCheckConnectPort`，不是 `HealthCheckPort`。
- `ServerGroupType` 会改变可用后端类型与协议，成员类型不匹配时即使语法通过也可能无法得到预期转发目标；排错先核对组类型、协议、健康检查与成员，再检查监听。
