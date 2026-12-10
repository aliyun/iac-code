# ALB 后端与健康检查

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

ALB 通过服务器组管理后端并判定健康状态。健康检查参数有两种维护方式：在 `ALIYUN::ALB::ServerGroup` 内联配置，或用 `ALIYUN::ALB::HealthCheckTemplate` 集中维护可复用模板；模板本身不含后端服务器，健康判定仍发生在服务器组与监听链路。

## 服务器组内联健康检查

`ALIYUN::ALB::ServerGroup` 用 `VpcId` 选择所属 VPC，常规拓扑中与实例同 VPC。同 VPC 的 ECS 后端可用 `ServerGroupType: Instance`，HTTP 后端用 `Protocol: HTTP`。`HealthCheckConfig` 在公开 ROS 属性表中为必填结构：显式开启 HTTP 健康检查时填写 `HealthCheckEnabled: true`、`HealthCheckProtocol: HTTP`，按需配置 `HealthCheckPath`、`HealthCheckConnectPort` 和 `HealthCheckCodes`（如 `["http_2xx"]`，可取 `http_2xx`/`http_3xx`/`http_4xx`/`http_5xx`）。`HealthCheckPath`、`HealthCheckHost`、`HealthCheckHttpVersion` 仅在 `HealthCheckProtocol: HTTP` 时生效。

同栈监听通过 `Fn::GetAtt` 取服务器组输出的 `ServerGroupId`；复用已有服务器组则经参数传入 ID。服务器组先于监听或转发规则可用，后端实例可由 ECS 资源创建，也可复用既有实例。

来源：[ALIYUN::ALB::ServerGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)。

## 健康检查模板约束

`ALIYUN::ALB::HealthCheckTemplate` 创建命名的健康检查模板，是独立资源，创建不依赖 VPC、实例或服务器组；用 `Fn::GetAtt` 取输出 `HealthCheckTemplateId`。会改变配置结论的约束：

- 必填 `HealthCheckTemplateName`：2–128 个字符，以大小写字母或中文开头，可包含数字、半角句号（.）、下划线（_）和短划线（-）；不合规会直接创建失败。
- `HealthCheckProtocol` 取 `HTTP`（默认）、`TCP`、`gRPC`。`HealthCheckPath`（1–80 字符、以 `/` 开头）与 `HealthCheckHost`（默认 `$SERVER_IP`，即后端私网 IP）仅在 HTTP 协议下生效；`HealthCheckHttpVersion` 取 `HTTP1.0`/`HTTP1.1`，默认 `HTTP1.1`。
- `HealthCheckCodes` 仅 HTTP/gRPC 生效：HTTP 下取 `http_2xx`（默认）、`http_3xx`、`http_4xx`、`http_5xx`；gRPC 下取 0–99（默认 0），最多 20 个范围值。
- `HealthCheckMethod` 仅 HTTP/gRPC 生效：`HEAD`（HTTP 默认）、`GET`、`POST`（gRPC 默认）；`GET` 响应超过 8 KB 会被截断，但不影响健康判定。
- 数值约束：`HealthCheckConnectPort` 0–65535，默认 `0` 表示使用后端端口；`HealthCheckInterval` 1–50 秒，默认 2；`HealthCheckTimeout` 1–300 秒，默认 5；`HealthyThreshold`、`UnhealthyThreshold` 均为 2–10 次，默认 3，分别表示连续成功/失败多少次才翻转健康状态。
- 可选 `ResourceGroupId` 指定资源组。

来源：[ALIYUN::ALB::HealthCheckTemplate schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)。

## 复用还是同栈创建

- 多个服务器组共享同一检查策略、需要集中修改时维护模板：复用已有模板直接传入既有模板 ID，同栈创建用 `Fn::GetAtt` 取 `HealthCheckTemplateId`；只服务单个服务器组的自包含交付直接内联 `HealthCheckConfig`。选定一条路径后以该处参数为准，避免两处配置漂移。
- 公开 ROS `ServerGroup` 属性表未提供引用健康检查模板的字段，健康检查经 `HealthCheckConfig` 内联；模板输出的 `HealthCheckTemplateId` 供支持引用模板的场景使用，使用前按目标资源 schema 或 API 核对。
- 模板仅适用于 ALB，不能套用到 CLB/NLB 的健康检查字段。修改共享模板会影响所有应用它的服务器组；只调整单个组时改该组的 `HealthCheckConfig`。删除模板前先确认没有服务器组仍在使用。

## 易错边界

- `HealthCheckTimeout` 小于 `HealthCheckInterval` 时超时设置无效，实际超时取间隔值；排查超时问题先看两者关系。
- HTTP 专用字段（路径、域名）在 TCP/gRPC 检查下不生效；排查配置未生效时先核对 `HealthCheckProtocol`。
- 模板与内联的协议覆盖不完全一致：模板明确支持 `gRPC`，内联 `HealthCheckProtocol` 的完整枚举按目标 ROS schema 回读核对，需要 gRPC 检查时先确认所选路径支持。
- 模板默认检查间隔 2 秒，与 NLB 公开属性表的默认 10 秒不同，跨产品迁移配置时逐项显式确认。
