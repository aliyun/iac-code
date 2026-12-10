# ALB 服务器组与健康检查

面向 `ALIYUN::ALB::ServerGroup` 与 `ALIYUN::ALB::HealthCheckTemplate` 的后端组织与健康检查决策。返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 需要为 ALB 挂载后端时创建 `ALIYUN::ALB::ServerGroup`；服务器组与 ALB 实例使用同一个 VPC，两处 `VpcId` 引用同一个已声明 VPC 参数。[ROS ALB ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- 多个服务器组需要一致的健康检查策略时，可先创建 `ALIYUN::ALB::HealthCheckTemplate` 集中维护；模板与服务器组的关联字段未在本文依据中覆盖，使用前查询目标 schema。

## 服务器组选型

- `ServerGroupType` 按后端形态选择 `Instance`、`Ip` 或 `Fc`；同 VPC 的 ECS 后端常用 `Instance`。
- `Protocol` 是后端协议，常见取值为 `HTTP`、`HTTPS` 或 `gRPC`；它与监听前端 `ListenerProtocol` 是两套枚举，不能互相替代。
- 调度算法 `Scheduler` 可选 `Wrr`、`Wlc`、`Sch`、`Uch`，仅在需要指定调度时写入。
- 会话保持通过 `StickySessionConfig.StickySessionEnabled` 开启；该对象与 `HealthCheckConfig` 相互独立，完整字段以目标 schema 为准。

## 服务器组健康检查

- `HealthCheckConfig` 是 `Properties` 下的独立对象，字段必须写在对象内部，不能按 API 或 SDK 参数名平铺。显式启用 HTTP 检查时写 `HealthCheckEnabled: true`、`HealthCheckProtocol: HTTP`，并按需填写 `HealthCheckPath`、`HealthCheckConnectPort` 与 `HealthCheckCodes`。
- 可调范围：`HealthCheckInterval` 为 1–50 秒，`HealthCheckTimeout` 为 1–300 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 各为 2–10 次；HTTP 检查可用 `HealthCheckMethod`（`GET`/`HEAD`）与 `HealthCheckHttpVersion`（`HTTP1.0`/`HTTP1.1`）。
- `HealthCheckCodes` 是可选列表，常见示例为 `http_2xx`；完整取值以官方定义为准，不要把本文示例当作校验白名单。

## 健康检查模板

- `ALIYUN::ALB::HealthCheckTemplate` 将检查策略沉淀为独立模板，输出 `HealthCheckTemplateId` 供后续引用；模板字段不要写进服务器组的 `HealthCheckConfig`。[ROS ALB HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)
- `HealthCheckTemplateName` 必填，长度为 2–128 字符；完整命名约束见官方资源定义。
- 常用字段：`HealthCheckProtocol` 取 `HTTP`（默认）、`TCP` 或 `gRPC`；`HealthCheckMethod` 取 `HEAD`（默认）、`GET` 或 `POST`；`HealthCheckInterval` 为 1–50 秒（默认 2 秒）；`HealthCheckConnectPort` 为 0–65535（默认 0，表示使用后端端口）。
- `HealthCheckPath` 以 `/` 开头且长度为 1–80 字符；`HealthCheckCodes` 为最多 20 项的列表；`HealthCheckHttpVersion` 取 `HTTP1.0` 或 `HTTP1.1`（默认 `HTTP1.1`）；`HealthCheckHost` 可用 `$SERVER_IP` 表示后端服务器内网 IP。

## 容易踩的坑

- 把前端监听协议写入服务器组 `Protocol`，或把 `HealthCheckConfig` 字段平铺到 `Properties` 顶层，都会造成字段误用。
- 健康检查模板与服务器组的绑定字段不在本文确认范围内，不要从字段名推断关联方式。
- 名称字段使用业务给定值；本文占位符只用于说明结构，不能替代实际名称。

## 官方来源

- [ROS ALB ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- [ROS ALB HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)
