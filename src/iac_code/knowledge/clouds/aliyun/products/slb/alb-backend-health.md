# 管理 ALB 服务器组与健康检查

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。本专题整理 `ALIYUN::ALB::ServerGroup` 的后端选择、内联健康检查，以及 `ALIYUN::ALB::HealthCheckTemplate` 的模板化决策。

## 何时采用

- 需要为 ALB 准备后端目标组时创建 `ALIYUN::ALB::ServerGroup`；监听默认转发与规则条件转发都通过服务器组 ID 引用它，不在监听或规则中内联后端成员。
- 单个服务器组需要专用检查参数时，直接配置 `Properties.HealthCheckConfig`；多个组复用同一组检查参数时，评估 `ALIYUN::ALB::HealthCheckTemplate`，并先核对目标 schema 中模板挂载到服务器组的属性与条件必填组合。
- 服务器成员绑定由单独的后端绑定资源负责，`ServerGroup` 本身不内联声明成员；仅明确需要绑定后端时才创建该资源并查询其 schema。

## 依赖与操作决策

- `ServerGroupName` 为必填名称，用户指定时逐字保留。`ServerGroupType` 常见取值为 `Instance`、`Ip`、`Fc`：同 VPC 的 ECS 后端用 `Instance`，直接指定后端 IP 用 `Ip`，两者须配置与 ALB 一致的 `VpcId`；函数计算后端用 `Fc`，其协议限制以[官方服务器组定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)为准。
- 后端协议常用 `HTTP`、`HTTPS`、`gRPC`。常见匹配关系：HTTP 后端可对应 HTTP/HTTPS/QUIC 前端，HTTPS 后端对应 HTTPS 前端，gRPC 后端对应 HTTPS/QUIC 前端；完整匹配表与大小写别名以官方定义为准。
- `Scheduler` 常见取值为 `Wrr`、`Wlc`、`Sch`、`Uch`，仅在需要表达调度语义时设置。会话保持开关位于 `StickySessionConfig.StickySessionEnabled`，不要提升为服务器组顶层属性。
- 健康检查属于服务器组：用 `HealthCheckConfig.HealthCheckEnabled: true` 开启，不要把 CLB 风格的 `HealthCheck` 写到监听。`HealthCheckProtocol` 常用 `HTTP`、`TCP`、`gRPC`；`HealthCheckPath` 以 `/` 开头；`HealthCheckConnectPort` 为 0–65535，`0` 表示使用后端端口。
- `HealthCheckCodes` 是状态码类别列表，常见示例 `http_2xx`，不是完整枚举或校验白名单；完整类别与适用协议以官方定义为准。常见有效范围：`HealthCheckInterval` 1–50 秒、`HealthCheckTimeout` 1–300 秒、`HealthyThreshold` 与 `UnhealthyThreshold` 2–10；必须使用完整字段名，`Interval`、`Timeout` 不是该配置内的别名。
- `ALIYUN::ALB::HealthCheckTemplate` 必填 `HealthCheckTemplateName`，长度 2–128 字符，完整命名规则见[官方模板定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)。常用字段包括 `HealthCheckProtocol`、以 `/` 开头的 `HealthCheckPath`、`HealthCheckConnectPort`（0–65535，`0` 表示使用后端端口）、`HealthCheckInterval`（1–50 秒）、最多 20 项的 `HealthCheckCodes`、`HealthCheckMethod`（`HEAD`、`GET`、`POST`）与 `HealthCheckHttpVersion`（`HTTP1.0`、`HTTP1.1`）；输出 `HealthCheckTemplateId` 供后续引用。
- 模板字段与服务器组内联 `HealthCheckConfig` 字段名相近但资源不同，层级和取值不能互相套用；未覆盖枚举与默认值以官方定义为准。

## 复用已有资源与同栈创建

- 同栈创建服务器组时，监听或规则用 `Ref` 或 `Fn::GetAtt` 取 `ServerGroupId` 供转发引用；复用已有服务器组时通过参数传入 ID，并核对 VPC、协议、调度与健康检查配置。
- 复用已有健康检查模板时，通过参数接收 `HealthCheckTemplateId`，不要重建模板；模板与服务器组的关联字段证据不全，以目标 `ALIYUN::ALB::ServerGroup` 或相关绑定资源 schema 为准，不从字段相似性推断绑定方式。
- 后端成员、函数计算服务或 IP 列表由对应绑定资源或参数提供；用户未要求时不主动创建额外绑定资源。

## 易错边界

- 把健康检查写到监听，或把 `StickySessionEnabled` 提升到服务器组顶层。
- `Instance` / `Ip` 服务器组与 ALB 分属不同 VPC，或把 CLB 的 `VServerGroupId`、`BackendServerPort` 写入 ALB 服务器组。
- 把 `HealthCheckTemplate` 字段提升到服务器组顶层，或将 `http_2xx` 等常见示例当作完整枚举。

## 官方参考

- [ALIYUN::ALB::ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- [ALIYUN::ALB::HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)
