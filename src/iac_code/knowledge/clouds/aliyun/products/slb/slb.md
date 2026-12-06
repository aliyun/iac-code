# 阿里云负载均衡选型指南

## 产品对比

| 产品 | 层级 | 协议 | 适用场景 |
|------|------|------|----------|
| CLB（传统型） | L4/L7 | TCP/UDP/HTTP/HTTPS | 通用场景，成本低 |
| ALB（应用型） | L7 | HTTP/HTTPS/QUIC | 高级路由、微服务网关 |
| NLB（网络型） | L4 | TCP/UDP/TCPSSL | 超高性能、极低延迟 |

### 选型决策树

```
需要 L7 路由（URL/Header/Cookie 转发）？
├── 是 → ALB（应用型负载均衡）
│         - 基于内容的路由
│         - 重写/重定向
│         - WAF 集成
│         - WebSocket/HTTP2
└── 否 → 需要超高性能（百万 QPS / 极低延迟）？
          ├── 是 → NLB（网络型负载均衡）
          │         - 保持客户端源 IP
          │         - UDP 支持
          └── 否 → CLB（传统型负载均衡）
                    - 成本最低
                    - 配置简单
                    - TCP/HTTP 均支持
```

## CLB 配置要点

涉及 3 个资源类型：
- `ALIYUN::SLB::LoadBalancer`：创建实例，关键属性 `AddressType`（internet/intranet）、`LoadBalancerSpec`
- `ALIYUN::SLB::Listener`：配置监听，关键属性 `Protocol`、`ListenerPort`、`BackendServerPort`、`HealthCheck`
- `ALIYUN::SLB::BackendServerAttachment`：绑定后端服务器

## ALB 配置要点

涉及 3 个资源类型：
- `ALIYUN::ALB::LoadBalancer`：创建实例，需配置 `ZoneMappings`（至少 2 个可用区）
- `ALIYUN::ALB::ServerGroup`：配置服务器组和健康检查
- `ALIYUN::ALB::Listener`：配置监听，通过 `DefaultActions` 的 `ForwardGroup` 关联 ServerGroup

## NLB 配置要点

适用于四层（L4）TCP/UDP/TCPSSL 入口，使用 ROS 资源类型 `ALIYUN::NLB::LoadBalancer`、`ALIYUN::NLB::ServerGroup`、`ALIYUN::NLB::Listener` 离线生成或修改 NLB 模板。本节字段依据官方 ROS 文档索引与受控 metadata 离线快照（检索于 2026-07-23）整理，绑定该快照版本，不代表最新线上 API；未覆盖字段、枚举或范围冲突、版本与地域差异应查询目标地域/版本的官方 schema，无法确认则在交付说明中注明。私网/公网、Ipv4/DualStack、PostPay、可用区数量、空服务器组与单监听等均为场景选择，不构成 NLB 产品级限制。下列属性路径均位于资源 `Properties` 下；`LoadBalancerBillingConfig`、`DeletionProtectionConfig`、`HealthCheckConfig` 是嵌套配置对象，`ZoneMappings`、`Servers`、`CertificateIds`、`HealthCheckHttpCode` 是列表，注意区分对象字段与列表项字段，不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 资源关系与网络归属

- 引用关系：`ALIYUN::NLB::Listener` 的 `LoadBalancerId` 直接 `Ref` 已声明的 `ALIYUN::NLB::LoadBalancer`，`ServerGroupId` 直接 `Ref` 已声明的 `ALIYUN::NLB::ServerGroup`；不使用 ALB 的 `DefaultActions`/`ForwardGroup` 结构。较新 runtime 另有多组转发能力（`ServerGroupTuples`），其归属与字段以目标版本官方 schema 为准，不得断言 NLB 不支持多组。
- `ALIYUN::NLB::LoadBalancer`（实例入口）必填 `VpcId`（String）、`AddressType`（String，枚举 `Internet`/`Intranet`）、`ZoneMappings`（List）；`ALIYUN::NLB::ServerGroup`（后端组）必填 `VpcId`（String）、`ServerGroupName`（String）。两者必须使用同一 `VpcId`。
- 可用区与交换机在 `Properties.ZoneMappings` 的列表项中声明，每项必填 `ZoneId`、`VSwitchId`；交换机必须属于该 `VpcId` 且位于对应可用区。常规高可用部署使用多可用区；数量约束存在版本/地域差异（旧版 metadata 为 2..3，较新 runtime 为 1..10，少数地域仅一个可用区），按目标地域与版本官方 schema 核验，不写死永久范围。
- 私网（`AddressType=Intranet`）实例无需公网 EIP、`AllocationId` 或 `BandwidthPackageId`。
- 外部 VPC、可用区、交换机与证书等已有资源输入应参数化引用，不在模板中填真实云 ID；参数类型与默认值按用户要求设置。外部输入参数可按 ROS 参数规范设置 `AssociationProperty`：VPC 参数用 `ALIYUN::ECS::VPC::VPCId`，可用区参数用 `ALIYUN::ECS::ZoneId`，交换机参数用 `ALIYUN::VPC::VSwitch::VSwitchId`，证书参数用 `ALIYUN::CAS::Certificate::CertificateId`；交换机参数通常需用 `AssociationPropertyMetadata` 关联 VPC 与对应可用区参数以联动过滤，取值见下方官方参数关联文档。

### 实例常用字段（ALIYUN::NLB::LoadBalancer）

- `AddressIpVersion`：本版本枚举 `Ipv4`/`DualStack`，大小写与 ALB 不同，不要照抄 ALB 写法。
- `LoadBalancerType`：取值 `network`。
- `Properties.LoadBalancerBillingConfig.PayType`：可用 `PostPay`。
- `Properties.DeletionProtectionConfig.Enabled`：String（`"true"`/`"false"` 等字符串），不能套用 ALB 的 `DeletionProtectionEnabled`（Boolean），两者不可互换。
- `CrossZoneEnabled`、`TrafficAffinityEnabled`：Boolean，按需显式设置。
- 输出属性 `LoadBalancerId`、`DNSName`；`Ref` 返回实例 ID，`DNSName` 必须用 `Fn::GetAtt` 从该资源获取。

### 服务器组常用字段（ALIYUN::NLB::ServerGroup）

- `ServerGroupType` 支持 `Instance`/`Ip`；`Protocol` 支持 `TCP`/`UDP`/`TCPSSL`；`Scheduler` 枚举 `Rr`/`Wrr`/`Sch`/`Tch`/`Qch`。
- 拼写差异：服务器组字段为 `AddressIPVersion`，实例字段为 `AddressIpVersion`，不可混用。
- `AnyPortEnabled`（全端口转发）、`PreserveClientIpEnabled`（保留客户端源 IP）、`PersistenceEnabled`（会话保持）：Boolean，属可选能力，仅在用户要求时启用，不默认补齐。
- 后端成员在 `Properties.Servers` 嵌套列表中配置，按需绑定；允许创建空组（不写 `Servers`），创建组与绑定后端是相互独立的操作，空组是场景选择而非产品限制。
- 输出属性 `ServerGroupId`；`Ref` 返回组 ID。

### 监听常用字段与协议配对（ALIYUN::NLB::Listener）

- 单服务器组转发场景必填 `ListenerProtocol`、`LoadBalancerId`、`ServerGroupId`；完整必填集合以目标官方 schema 为准。
- `ListenerProtocol` 枚举 `TCP`/`UDP`/`TCPSSL`。单端口 `ListenerPort` 为 Integer，范围 1..65535；本版本另有 `ListenerPort=0` 配合 `StartPort`/`EndPort` 的端口范围监听能力，启用条件以目标版本官方 schema 为准，不得写成 NLB 永远禁止端口 0。
- 协议配对：不要假设「服务器组协议必须与监听协议一致」。`TCP` 监听配 `TCP` 服务器组，`UDP` 监听配 `UDP` 组；`TCPSSL` 在监听侧终止 TLS 且后端走明文 TCP 时，服务器组 `Protocol` 选 `TCP`，并关闭该组的 `PreserveClientIpEnabled`。
- 证书：`TCPSSL` 监听用 `CertificateIds`（证书 ID 字符串列表），列表项可 `Ref` 外部必填证书参数（证书预先上传至阿里云证书管理服务 CAS）；不使用 ALB 的 `Certificates` 对象列表。
- `Enable`、`ProxyProtocolEnabled`：Boolean；`IdleTimeout` 为整数，单位为秒。2026-12-06 查询的 GetResourceType 范围为 1–900，公开 ROS 属性说明为 1–60。按目标协议、地域和部署版本的约束设置。
- 输出属性 `ListenerId`、`ListenerPort`；`Ref` 返回监听 ID。

### 健康检查（ServerGroup.Properties.HealthCheckConfig）

NLB 健康检查配置在服务器组的 `Properties.HealthCheckConfig` 嵌套对象内，不在监听上：
- `HealthCheckEnabled`：Boolean；需要健康检查时显式写 `true`。
- `HealthCheckType`：枚举 `Tcp`/`Http`。
- HTTP 检查字段为 `HealthCheckUrl`、`HttpCheckMethod`、`HealthCheckConnectPort`，不要套用 ALB 的 `HealthCheckProtocol`/`HealthCheckPath`/`HealthCheckMethod`。`HttpCheckMethod` 为可选，仅在 `HealthCheckType=Http` 时生效。公开 ROS 文档列出 `GET`（默认）和 `HEAD`。
- `HealthCheckConnectPort`：Integer，0..65535；`0` 表示沿用后端服务器端口，是合法语义而非无效值；用户指定检查端口时按用户值填写。
- `HealthCheckConnectTimeout`：Integer，1..300；`HealthCheckInterval` 为整数，单位为秒。2026-12-06 查询的 GetResourceType 范围为 1–50，公开 ROS 属性说明为 5–50，默认值为 10。`HealthyThreshold`/`UnhealthyThreshold`：Integer，2..10。
- `HealthCheckHttpCode`：String 列表；`HealthCheckDomain`：String。
- 检查路径、端口、阈值、间隔等按用户需求填写，本文不固化任何示例业务值。

### 模板编写通用约束

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须原样使用，`Ref`/`Fn::GetAtt` 必须绑定这些 ID；不得自行改名、添加后缀或用示例名称替代。修改模板时保留用户命名及未授权改动的参数、Outputs、Metadata 与无关资源属性。
- 引用规则（两个运算符的合法目标不同，不可合并）：`Ref` 可引用已声明资源、已声明参数或支持的 ROS 伪参数，如 `{"Ref": "<资源逻辑ID或参数名>"}`；`Fn::GetAtt` 只能获取已声明资源的合法属性，如 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`，不能把参数或伪参数作为被取属性的资源。
- 最小属性原则：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如全端口、会话保持、跨区开关、Proxy Protocol、端口范围、多组）可以介绍，但仅在用户要求或满足启用条件时写入模板。
- 资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 查询顺序与字段核验：先用 `read_file` 读取本页 `knowledge://clouds/aliyun/products/slb/slb.md` 的 NLB 部分；模板整体结构查 `knowledge://clouds/aliyun/products/ros/ros-template.md`，参数与 `AssociationProperty` 写法查 `knowledge://clouds/aliyun/products/ros/template-parameters.md`；字段、枚举与范围再对照下方官方 ROS 资源文档与目标版本 schema/metadata。本文未覆盖或版本冲突的必需字段必须经官方 schema 确认，无法确认时在交付说明中注明。
- 校验重试：离线校验报错时，按报错字段对照本节与官方 schema 定位差异，仅修正相关属性，保留其余已确认内容，不凭报错猜测未覆盖字段。
- 离线校验要点：模板可解析为合法 JSON；必填属性齐全；`Ref`/`Fn::GetAtt` 目标均已声明且属性合法、类型正确；`ZoneMappings` 各项的交换机与可用区、VPC 归属一致；监听与服务器组协议配对；TCPSSL 已引用证书；健康检查字段位于 `ServerGroup.Properties.HealthCheckConfig`。离线校验不等同于部署或运行时验证，不调用云 API、不查询库存、不部署。
- 证明范围：本页面知识支撑模板生成与离线校验；库存、配额、权限、证书有效性与运行时健康不在离线证明范围内，不得宣称资源已部署或运行正常。

### 官方来源与适用条件

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup
- https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener
- https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses
- https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/

以上字段、枚举与范围绑定所引官方文档及离线 metadata 快照；地域与版本差异按目标环境另行核验。

## HTTPS 配置建议

- 证书上传到阿里云证书管理服务（SSL Certificates Service）
- SLB/ALB 监听器配置 HTTPS，引用证书 ID
- HTTP → HTTPS 重定向：ALB 支持配置监听器重定向规则

## 健康检查最佳实践

- 配置专用健康检查接口（如 `/health`），返回 200 即视为健康
- 阈值设置：健康阈值 3 次，不健康阈值 3 次，间隔 5 秒
- 避免用业务接口做健康检查（防止误判）

## 会话保持

- CLB：支持基于 Cookie 的会话保持
- ALB：支持基于 Cookie 和源 IP 的会话保持
- 无状态应用：不需要会话保持，水平扩展更灵活
