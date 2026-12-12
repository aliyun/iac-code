# ASM 能力配置与易错边界

主入口：[阿里云服务网格 ASM](knowledge://clouds/aliyun/products/asm/asm.md)。本页整理 `ALIYUN::ASM::ServiceMesh` 可选能力中会改变设计、配置或排查结论的条件，在实例规格确定后阅读（选型见[实例规格与版本的选型条件](knowledge://clouds/aliyun/products/asm/asm-edition-selection.md)）。属性全量定义见官方资源页与 ROS `GetResourceType` schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh

## 计费与公网暴露

何时读：确定成本模型与控制面访问面时。

- `ChargeType` 指实例绑定 CLB 的付费类型：`PayOnDemand` 按量付费、`PrePay` 包年包月。schema AllowedValues 还接受等价写法：`PayAsYouGo`、`PostPaid`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`Prepay`、`PREPAY`、`PRE`；不得写入枚举之外的值。
- 仅 `ChargeType` 为 `PrePay` 时以下字段有效：`Period`（包年包月时长，1–36 个月）、`AutoRenew`（是否自动续费）、`AutoRenewPeriod`（续费周期，取值 1、2、3、6）。按量付费场景不要填写这些包年包月属性。
- `ApiServerLoadBalancerSpec`（APIServer 绑定 CLB 规格）枚举：`slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium`、`slb.s3.large`。`PilotLoadBalancerSpec`（控制面 Istio Pilot 绑定 SLB 规格）常见示例 `slb.s1.small`、`slb.s2.small`，完整枚举查官方 schema。
- `ApiServerPublicEip`、`PilotPublicEip` 默认 `false`（不暴露公网）；置 `true` 才把 APIServer / Istio Pilot 暴露到公网，属安全面决策，无公网访问需求不要开启，也无需主动写入默认值。

## 访问日志与控制面日志

- `AccessLogEnabled`（boolean，默认 `false`）与 `AccessLogFile`（string，`""` 关闭、`/dev/stdout` 开启）是两个不同开关，不得混用或互相替代。
- `AccessLogFormat` 须为 JSON 字符串，仅在启用访问日志时可用；`AccessLogProject` 指定访问日志投递的日志服务 SLS Project。
- Envoy gRPC 日志服务（ALS）：`AccessLogServiceEnabled` 开关，`AccessLogServiceHost` 服务地址，`AccessLogServicePort` 端口（0–65535）。
- 控制面日志：`ControlPlaneLogEnabled` 开关 + `ControlPlaneLogProject`（SLS Project）。

## 可观测与审计（有服务开通前置）

- `Telemetry` 启用 Prometheus 监控，推荐使用托管 Prometheus；`CustomizedPrometheus` 仅表示改用自建 Prometheus，需配合 `PrometheusUrl`，与 `Telemetry` 职责不同，不能互相替代。
- `KialiEnabled`（网格拓扑）前置：先启用 Prometheus 监控。
- `Tracing`（链路追踪）前置：已开通阿里云链路追踪服务；`TraceSampling` 为采样百分比；`CustomizedZipkin` 选择自建 Zipkin。
- `EnableAudit`（网格审计）前置：已开通日志服务 SLS；`AuditProject` 默认 `mesh-log-{meshId}`。
- 上述服务开通是账号侧前置，不是模板属性，写开关字段不能替代开通动作。

## 流量治理

- `IncludeIPRanges` 限定允许访问代理的 IP 地址范围；`ExcludeIPRanges`、`ExcludeInboundPorts`、`ExcludeOutboundPorts` 将指定 IP 范围/入站端口/出站端口排除在流量管理之外。排查「流量未被网格接管」时先检查这些排除项。
- `DNSProxyingEnabled`（DNS 代理）默认 `false`；`LocalityLoadBalancing`（就近路由）默认 `false`，其配置写在 `LocalityLBConf`（string）；`OutboundTrafficPolicy` 控制实例出站流量策略。

## 功能开关与外部依赖

- `OpaEnabled`（默认 `false`）启用 OPA，配置在 `Properties.OPA`（map）；`MSEEnabled`（默认 `false`）启用微服务引擎 MSE。
- `GatewayAPIEnabled` 启用 Gateway API；`FilterGatewayClusterConfig` 启用网关配置过滤。
- `ConfigSourceEnabled` + `ConfigSourceNacosID`：对接外部服务注册中心，依赖已有 Nacos 注册中心实例的 ID。
- `CRAggregationEnabled`：数据面集群经 Kubernetes API 访问 Istio 资源，要求 ASM 实例版本不低于 v1.9.7.93，低版本实例不要开启。
- `EnableCRHistory`：Istio 资源历史版本管理。
- `MultiBufferEnabled`：基于 MultiBuffer 的 TLS 性能优化；`MultiBufferPollDelay` 为启用状态同步周期，默认 `30s`。
- `EnableAmbient`（Ambient 数据面模式）、`EnableACMG`、`EnableSDSServer`（SDS 服务）、`DubboFilterEnabled`、`MysqlFilterEnabled`、`WebAssemblyFilterEnabled` 等开关的默认值与细节以官方定义为准，使用前核对。数据面 Sidecar 与 Ambient 模式的取舍见[官方产品概述](https://help.aliyun.com/zh/asm/product-overview/what-is-asm)。
- `PlaygroundScene`（string）：指定后创建 ASM playground 实验实例，属特殊场景，不能当作常规创建方式；常见示例 `ewmaLb`，完整枚举查官方 schema。

## 自定义 CA

- `UseExistingCA`（boolean）决定是否复用已有 CA；`ExistingCaType`（string）值 `1` 表示 Istiod 自签证书（对应 istio-ca-secret），其余取值摘录不完整，使用前查官方 schema。
- `ExistingCaCert`、`ExistingCaKey`、`ExistingRootCaCert`、`ExistingRootCaKey`（均为 string）提供已有 CA 证书与私钥；`CertChain` 为 CaCert 到 RootCert 的证书链，至少包含两张证书。
- 私钥属敏感数据，经参数传入并按需遮蔽，不要在模板中明文散布。

## 嵌套配置对象

- `Properties.OPA`（map，OPA 设置）与 `Properties.Proxy`（map，Proxy 设置）：官方摘要未给出子字段，需要时查询官方 schema 获取完整属性路径。嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项层级；不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。
