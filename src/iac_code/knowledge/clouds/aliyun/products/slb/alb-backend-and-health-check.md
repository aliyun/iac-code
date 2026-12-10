# ALB 后端与健康检查

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用与组合顺序

`ALIYUN::ALB::ServerGroup` 是 ALB 的后端池，用来统一后端协议、调度、健康检查和会话保持策略。后端服务器不要内联写在 ServerGroup 中；创建组后用 `ALIYUN::ALB::BackendServerAttachment` 挂载 ECS、ENI、ECI 或 IP 后端。若健康检查策略只服务一个服务器组，直接在该组的 `HealthCheckConfig` 中配置；若需要沉淀可复用模板，用 `ALIYUN::ALB::HealthCheckTemplate` 创建模板并输出模板 ID。创建模板不等于自动应用到服务器组，见下文边界。

## ALIYUN::ALB::ServerGroup

创建后端服务器组。必填 `ServerGroupName`；`HealthCheckConfig` 是健康检查结构，内部必填 `HealthCheckEnabled`。`VpcId` 限定可加入该组的后端范围，`Instance`、`Ip` 类型后端须与 ALB 所在 VPC 一致，函数计算等形态以官方完整定义为准。`ServerGroupType` 常见示例包括 `Instance`、`Ip`、`Fc`，其中 `Fc` 后端仅支持 HTTP 协议；后端协议 `Protocol` 常见示例包括 `HTTP`、`HTTPS`、`gRPC`；调度算法 `Scheduler` 常见示例包括 `Wrr`、`Wlc`、`Sch`、`Uch`。前端与后端协议的兼容组合会改变选型：常见示例为 HTTP 后端用于 HTTP/HTTPS/QUIC 前端，HTTPS 后端用于 HTTPS 前端，gRPC 后端用于 HTTPS/QUIC 前端。`Ref` 返回 `ServerGroupId`。参见 [ALB 服务器组资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)。

`HealthCheckConfig` 内使用完整字段名：`HealthCheckProtocol` 选择健康检查协议，常见示例包括 `HTTP`、`HTTPS`、`TCP`、`gRPC`；`HealthCheckConnectPort` 为 0–65535，`0` 表示使用后端服务器端口，字段名不是 `HealthCheckPort`；HTTP/HTTPS 检查的 `HealthCheckPath` 必须以 `/` 开头；`HealthCheckCodes` 使用 `http_2xx` 等 HTTP 状态码类别值，仅适用于 HTTP 类检查；`HealthCheckInterval` 为 1–50 秒，`HealthCheckTimeout` 为 1–300 秒；`HealthyThreshold` 与 `UnhealthyThreshold` 常见范围为 2–10。会话保持使用嵌套的 `StickySessionConfig`，不要在 ServerGroup 顶层写布尔开关。

## ALIYUN::ALB::BackendServerAttachment

向同栈创建或已有的服务器组添加后端服务器。必填 `ServerGroupId` 指向目标服务器组，同栈资源可用 `Ref` 或 `Fn::GetAtt` 取 `ServerGroupId`；必填 `Servers` 是服务器列表，单个资源最多支持 40 个服务器项。每个服务器项必填 `ServerType` 与 `ServerId`：`ServerType` 常见取值包括 `Ecs`、`Eni`、`Eci`、`Ip`，对应 `ServerId` 分别为实例 ID、弹性网卡 ID、弹性容器实例 ID 或 IP 地址；`Port` 为 1–65535；`Weight` 为 0–100，默认值 100；ENI 多 IP 场景可按资源定义配置 `ServerIp`。成员需要独立扩缩容或替换时，优先调整 BackendServerAttachment，而不是重建整个 ServerGroup；复用已有服务器组时，把服务器组 ID 和服务器清单作为参数传入。不要把 CLB 的 `VServerGroupId`、`BackendServerPort` 或内联成员结构用于 ALB。参见 [ALB 后端挂载资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)。

## ALIYUN::ALB::HealthCheckTemplate

创建可复用的健康检查模板。必填 `HealthCheckTemplateName`，长度为 2–128 个英文或中文字符，以英文字母或中文开头；创建成功后通过 `Fn::GetAtt` 取 `HealthCheckTemplateId`。`HealthCheckProtocol` 常见取值包括 `HTTP`、`TCP`、`gRPC`；HTTP 检查方法 `HealthCheckMethod` 常见取值包括 `HEAD`、`GET`、`POST`；HTTP 版本 `HealthCheckHttpVersion` 常见取值包括 `HTTP1.0`、`HTTP1.1`；`HealthCheckPath` 为 1–80 个字符且以 `/` 开头；`HealthCheckConnectPort` 为 0–65535，默认 `0` 表示使用后端端口；`HealthCheckInterval` 为 1–50 秒；`HealthCheckTimeout` 小于间隔时按间隔处理；`HealthCheckHost`、`HealthCheckCodes` 等字段仅适用于相应协议场景，不能把 HTTP 健康检查字段套到 TCP 检查上。参见 [ALB 健康检查模板资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)。

注意：当前 ROS `ALIYUN::ALB::ServerGroup` 通过 `HealthCheckConfig` 直接配置健康检查，未提供 `HealthCheckTemplateId` 属性；创建模板资源不等于自动应用到服务器组。是否以及如何在目标版本中应用模板，应查询对应资源 schema 或操作文档，不要在模板中推断缺失字段。

## 易错边界

- 健康检查位置在 ServerGroup，不在 Listener；字段名是 `HealthCheckConnectPort`，不是 `HealthCheckPort`。
- 服务器组成员和权重由 BackendServerAttachment 或 Rule 动作承担，不要复制 CLB 的后端字段结构。
- 健康检查协议、路径、状态码和方法存在条件依赖；只引用官方当前 schema 允许的组合。
