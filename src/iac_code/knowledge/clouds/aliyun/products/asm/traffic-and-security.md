# 流量治理与安全扩展配置

本页说明 `ALIYUN::ASM::ServiceMesh` 的流量拦截范围、路由与性能开关、协议与策略扩展及自定义 CA 的配置判断，属性依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-asm-servicemesh#concept-2021059)。

## 流量拦截范围

- `IncludeIPRanges` 限定允许访问代理的 IP 范围；`ExcludeIPRanges`、`ExcludeInboundPorts`、`ExcludeOutboundPorts` 把指定 IP 范围或端口排除在流量管理之外。数据库直连、特殊中间件端口等不希望被 Sidecar 接管的流量，用排除项显式声明而不是关闭整个治理，排查“流量未被劫持/被误劫持”时先核对这组属性。
- `DNSProxyingEnabled`（默认 `false`）启用 DNS 代理；`OutboundTrafficPolicy` 决定实例出站流量策略，取值以官方 schema 为准。
- `Proxy`（map）承载 Sidecar 代理设置；子字段未在本文核实，需要时查官方 schema 获取完整属性路径。

## 就近路由与 TLS 性能

- `LocalityLoadBalancing`（默认 `false`）启用流量就近路由，细化配置写在 `LocalityLBConf`（string）；多可用区/多地域部署降低跨区延迟时才需要。
- `MultiBufferEnabled` 启用基于 MultiBuffer 的 TLS 性能优化；`MultiBufferPollDelay` 为启用状态同步周期，默认 `30s`。

## 协议与策略扩展开关

按需启用，不主动补齐默认值；默认值或完整描述未核实的开关，使用前核对官方 schema：

- 协议过滤器：`DubboFilterEnabled`、`MysqlFilterEnabled`、`WebAssemblyFilterEnabled`，仅网格内确有对应协议治理需求时开启。
- 策略执行：`OpaEnabled`（默认 `false`）启用 OPA，细节配置在 `OPA`（map）配置对象，子字段查官方 schema。
- 网关：`GatewayAPIEnabled` 启用 Gateway API；`FilterGatewayClusterConfig` 启用网关配置过滤，用于控制下发到集群的网关配置范围。
- 微服务生态：`MSEEnabled`（默认 `false`）启用微服务引擎 MSE 对接。
- Istio 资源管理：`EnableCRHistory` 启用 Istio 资源历史版本管理，便于配置回滚排查。
- 证书与模式：`EnableSDSServer` 启用 Secret Discovery Service（SDS）；`EnableAmbient` 启用 ambient 模式；`EnableACMG` 的含义与取值先查官方定义再使用。
- 嵌套配置对象（`OPA`、`Proxy`）的字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。

## 自定义 CA

- `UseExistingCA`（boolean）决定是否使用已有 CA 替代网格自签体系。
- `ExistingCaType`（string）标识已有证书类型：`1` 表示 Istiod 自签证书（对应 istio-ca-secret Secret）；其余取值以官方 schema 为准，使用前核对。
- `ExistingCaCert`、`ExistingCaKey`、`ExistingRootCaCert`、`ExistingRootCaKey`（均为 string）传入已有 CA 证书与私钥；`CertChain` 为从 CaCert 到 RootCert 的证书链，至少包含两张证书。
- CA 私钥属敏感值，建议经参数传入并按需设置 `NoEcho`，不要硬编码在模板正文中。
