# 组建 ALB 后端与健康检查

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

## 何时采用

- 模板需要决定后端目标、调度、健康检查或成员生命周期时，声明 `ALIYUN::ALB::ServerGroup`；只调整监听或规则而复用已有后端时，用参数传入服务器组 ID。
- 后端成员也应由栈管理时，在服务器组之后声明 `ALIYUN::ALB::BackendServerAttachment`；成员由外部系统维护时，可只创建或引用服务器组。
- 需要沉淀可复用的健康检查参数时，可声明 `ALIYUN::ALB::HealthCheckTemplate`。该资源独立存在，不要凭名称推断它一定是 ServerGroup 的嵌套字段；与服务器组的挂载字段以目标 schema 为准。

## 服务器组

- `ALIYUN::ALB::ServerGroup` 必填 `ServerGroupName`、`HealthCheckConfig` 和 `HealthCheckConfig.HealthCheckEnabled`。依据：[ROS ServerGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)。
- `ServerGroupType` 支持 `Instance`、`Ip`、`Fc`。`Instance` 或 `Ip` 类型应设置 `VpcId`，并与 ALB 保持同 VPC；`Fc` 的后端协议仅支持 `HTTP`，其余字段要求不要从这两类规则推断。
- 后端 `Protocol` 支持 `HTTP`、`HTTPS`、`gRPC`、`GRPC`。可对应的前端协议：
  - `HTTP` 后端可对应 `HTTP`、`HTTPS`、`QUIC` 监听。
  - `HTTPS` 后端仅对应 `HTTPS` 监听。
  - `gRPC` / `GRPC` 后端可对应 `HTTPS`、`QUIC` 监听。
- `Scheduler` 支持 `Wrr`、`Wlc`、`Sch`、`Uch`。粘性会话开关位于 `StickySessionConfig.StickySessionEnabled`，不是资源 `Properties` 的直接字段。
- 同栈服务器组可通过 `Ref` 或 `Fn::GetAtt: ServerGroupId` 供监听、规则和成员绑定引用；复用已有组时传入 ID，并在云侧核验 VPC、协议和成员状态。

## 健康检查

健康检查配置位于 `ServerGroup.Properties.HealthCheckConfig`，不是 Listener 的 `HealthCheck` 字段。只保留会影响判断的字段：

- `HealthCheckProtocol` 支持 `HTTP`、`HTTPS`、`TCP`、`gRPC`、`GRPC`。
- `HealthCheckConnectPort` 范围为 `0..65535`，`0` 表示使用后端端口。
- `HealthCheckPath` 必须以 `/` 开头；`HealthCheckCodes` 最多 20 项。HTTP 的 `http_2xx` 等只是常见示例，不是完整枚举或校验白名单；gRPC 使用专用状态码或区间，范围为 `0..99`，不要套用 HTTP 类别。
- `HealthCheckInterval` 为 `1..50` 秒，`HealthCheckTimeout` 为 `1..300` 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 均为 `2..10`。
- 必须使用完整字段名；`Interval`、`Timeout` 不是 `HealthCheckConfig` 的字段别名。

## 独立健康检查模板

- `ALIYUN::ALB::HealthCheckTemplate` 必填 `HealthCheckTemplateName`，名称为 2–128 个字符，以字母或中文开头，可包含中英文、数字、半角句号（.）、下划线（_）和短划线（-）。可用输出为 `HealthCheckTemplateId`。依据：[ROS HealthCheckTemplate schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)。
- `HealthCheckProtocol` 支持 `HTTP`、`TCP`、`gRPC`，默认 `HTTP`。`HealthCheckHost`、`HealthCheckMethod`、`HealthCheckPath` 仅在 `HTTP` 检查时生效；`HealthCheckCodes` 在 `HTTP` 或 `gRPC` 检查时生效。TCP 检查不要照抄 HTTP 路径与状态码字段。
- `HealthCheckInterval` 范围为 `1..50` 秒，默认 `2` 秒；`HealthCheckTimeout` 范围为 `1..300` 秒，默认 `5` 秒。若超时值小于间隔值，超时值不生效，实际超时时间取间隔值。
- 模板只保存健康检查参数，不表示后端成员或监听已创建；不要为了使用模板而额外声明无关资源。

## 绑定后端成员

`ALIYUN::ALB::BackendServerAttachment` 是独立资源，不是 `ServerGroup` 的顶层 `Servers` 字段。依据：[ROS BackendServerAttachment schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)。

- 必填 `ServerGroupId` 和 `Servers`；`Servers` 列表最多 40 项。
- 列表项必填 `ServerId`、`ServerType`。`ServerType` 支持 `Ecs`、`Eni`、`Eci`、`Ip`；`ServerId` 填对应实例、弹性网卡、容器实例或 IP。
- 可选 `Port` 为 `1..65535`，`Weight` 为 `0..100` 且默认 `100`，`Description` 为 `2..256` 个字符。`ServerIp` 用于 ENI 多 IP 场景。
- `ServerGroupId` 不可更新，`Servers` 可更新。替换服务器组会同时影响监听、规则和成员绑定，应同步评估引用。
- 同栈成员绑定时引用同栈 `ServerGroupId`；绑定已有服务器组时用参数传入 ID。模板引用不能证明后端端口已监听、健康检查已通过或权限已授予。

## 易错边界

- 是否创建空组、是否绑定成员由业务需求决定，不要为了补齐默认值而添加成员或无关资源。
- 健康检查模板与服务器组直接健康检查是两种声明方式；未获任务或条件要求时，不要混写字段路径。
- 服务器组与 ALB 的 VPC、地域和协议兼容性需要在部署前核对；离线模板校验不等于运行时健康验证。
