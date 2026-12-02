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

NLB（网络型负载均衡）面向 L4 的 TCP/UDP/TCPSSL 场景，涉及 `ALIYUN::NLB::LoadBalancer`（实例）、`ALIYUN::NLB::ServerGroup`（后端服务器组）、`ALIYUN::NLB::Listener`（监听）三个资源类型。以下字段、类型、枚举与范围依据官方 ROS 文档及受控 metadata 离线快照（检索于 2026-07-23），行为绑定该冻结版本，不代表最新线上 API；不同地域/版本可能不同，未覆盖字段、枚举或范围冲突须按目标官方 schema 核验。不得凭记忆、字段名或 API/SDK 参数推断 ROS 层级，也不得照抄 ALB/CLB 字段名。

### 查阅导航与检索顺序

- 使用内置 `iac-aliyun` 技能，通过 `read_file` 读取本页 `knowledge://clouds/aliyun/products/slb/slb.md` 的 NLB 部分；模板整体结构与写法查 `knowledge://clouds/aliyun/products/ros/ros-template.md`；参数规范（参数化要求、`AssociationProperty`/`AssociationPropertyMetadata`、Label 等）查 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。
- 检索顺序：先读本节字段、层级与配对规则，再按上述模板与参数规范核对写法；本节未覆盖或版本冲突的字段，按目标地域/版本查询官方 schema（官方来源见本节末尾），无法确认时在交付中明确说明，不凭记忆补写。
- 离线校验失败时，先核对字段所属资源、完整属性路径与枚举拼写（如 `AddressIpVersion` 与 `AddressIPVersion`、`HealthCheckConfig` 各子字段），修正后重新校验；不要以反复重写整个模板代替定位。

### 资源引用关系与网络归属

- `ALIYUN::NLB::LoadBalancer`：实例归属一个 VPC，必填 `Properties.VpcId`（String）、`Properties.AddressType`（String，枚举 `Internet`/`Intranet`）、`Properties.ZoneMappings`（List）；可用区与交换机由 `ZoneMappings` 决定。
- `ALIYUN::NLB::ServerGroup`：必填 `Properties.VpcId`（String）、`Properties.ServerGroupName`（String），须与实例归属同一 VPC。后端成员是单独的 `Properties.Servers` 嵌套列表；可先创建空组、不绑定后端，后续按需添加成员。
- `ALIYUN::NLB::Listener`：单服务器组写法必填 `Properties.ListenerProtocol`、`Properties.LoadBalancerId`、`Properties.ServerGroupId`（受控单目标子集，完整必填集合以目标官方 schema 为准）；后两者直接 `Ref` 本模板已声明的 LoadBalancer 与 ServerGroup 资源，不使用 ALB 的 `DefaultActions`/`ForwardGroup`。
- `Properties.ZoneMappings` 列表项必填 `ZoneId`、`VSwitchId`；交换机须属于实例所在 VPC 且位于对应可用区。常规部署使用多可用区提高可用性；条目数范围随地域与版本变化（历史 metadata 为 2..3，较新 runtime 为 1..10，少数地域仅一个可用区），按目标地域与版本核验，不写死永久范围，也不把某次场景的固定数量当成产品约束。
- 复用既有网络时，VPC、可用区、交换机、证书等外部输入应参数化（必填 String、不设默认值、不硬编码真实云 ID）。
- 输出属性：LoadBalancer 返回 `LoadBalancerId`、`DNSName`（`DNSName` 必须用 `Fn::GetAtt` 获取）；ServerGroup 返回 `ServerGroupId`；Listener 返回 `ListenerId`、`ListenerPort`。三者 `Ref` 均返回对应 ID。

监听引用最短局部示例（占位符；逻辑 ID 与参数名以用户指定为准）：

```json
"ListenerProtocol": "TCPSSL",
"LoadBalancerId": { "Ref": "<LoadBalancerLogicalID>" },
"ServerGroupId": { "Ref": "<ServerGroupLogicalID>" },
"CertificateIds": [ { "Ref": "<CertificateIdParameterName>" } ]
```

### LoadBalancer 常用字段与条件

- 私网（`AddressType: Intranet`）无需公网 EIP/`AllocationId` 或 `BandwidthPackageId`。
- `Properties.AddressIpVersion`：所核验版本枚举 `Ipv4`/`DualStack`，注意大小写，不要从 ALB 复制；其他版本可能不同，需核验。
- `Properties.LoadBalancerType`：使用 `network`。
- `Properties.LoadBalancerBillingConfig.PayType`：嵌套计费配置对象，可用 `PostPay`。
- `Properties.DeletionProtectionConfig.Enabled`：String（`"true"`/`"false"` 等字符串），不能套用 ALB 的 `DeletionProtectionEnabled`（Boolean）。
- `Properties.CrossZoneEnabled`、`Properties.TrafficAffinityEnabled`：Boolean，按需启用，不主动补齐。

### ServerGroup 常用字段

- `Properties.ServerGroupType`：`Instance`/`Ip`；`Properties.Protocol`：`TCP`/`UDP`/`TCPSSL`，须与监听协议配对（见下节）；`Properties.Scheduler`：`Rr`/`Wrr`/`Sch`/`Tch`/`Qch`。
- `Properties.AddressIPVersion`：字段拼写与 LoadBalancer 的 `AddressIpVersion` 不同，两者不可混用。
- 可选能力（Boolean，按需显式启用，不主动补默认值）：`Properties.AnyPortEnabled`（全端口转发）、`Properties.PreserveClientIpEnabled`（客户端源 IP 保持）、`Properties.PersistenceEnabled`（会话保持）。

### Listener 协议、端口、证书与配对

- `Properties.ListenerProtocol`：`TCP`/`UDP`/`TCPSSL`。
- 单端口 `Properties.ListenerPort`：Integer，1..65535；对应版本还支持 `ListenerPort=0` 配合 `Properties.StartPort`/`Properties.EndPort` 的端口范围能力（按目标版本核验），不能写成 NLB 永远禁止端口 0。
- 协议配对：TCPSSL 在监听侧终止 TLS、后端为普通 TCP 服务器时，服务器组 `Properties.Protocol` 选 `TCP`；UDP 监听与 UDP 服务器组配对。
- TCPSSL 证书：`Properties.CertificateIds` 为证书 ID 字符串列表，列表项直接 `Ref` 外部必填证书参数；不使用 ALB 的 `Certificates` 对象列表。
- `Properties.Enable`、`Properties.ProxyProtocolEnabled`：Boolean；`Properties.IdleTimeout`：Integer，1..900（秒）。长连接/长流场景应显式设置 `IdleTimeout`，避免依赖隐含默认值导致连接被提前回收；具体取值按用户需求。
- 较新 runtime 另存在 `ServerGroupTuples` 多服务器组能力；单 `ServerGroupId` 只是常用单目标写法，不能据此断言 NLB 不支持多组，是否可用以目标版本 schema 为准。

### 健康检查（ServerGroup.HealthCheckConfig，易错差异）

健康检查配置在 `ALIYUN::NLB::ServerGroup` 的 `Properties.HealthCheckConfig` 嵌套对象，不在 Listener 上：

- `Properties.HealthCheckConfig.HealthCheckEnabled`：Boolean，需要健康检查时显式开启。不要写成 `HealthCheck.Enabled`，也不要套用 ALB 字段名。
- `Properties.HealthCheckConfig.HealthCheckType`：枚举 `Tcp`/`Http`。
- HTTP 检查使用 `Properties.HealthCheckConfig.HealthCheckUrl`、`HttpCheckMethod`、`HealthCheckConnectPort`，不要与 ALB 的 `HealthCheckProtocol`/`HealthCheckPath`/`HealthCheckMethod` 混用。部分版本 metadata 将 `HttpCheckMethod` 标为必填，HTTP 检查应显式指定方法（如 `GET`），不依赖隐含默认值；该标记不表示 Tcp 检查需要 HTTP 方法。
- `Properties.HealthCheckConfig.HealthCheckConnectPort`：Integer，0..65535；`0` 表示沿用后端服务器端口的默认语义，是合法值而非无效值；需要独立检查端口时显式指定非零端口。
- `Properties.HealthCheckConfig.HealthCheckConnectTimeout`：Integer，1..300；`HealthCheckInterval`：Integer，1..50；`HealthyThreshold`/`UnhealthyThreshold`：Integer，2..10。
- `Properties.HealthCheckConfig.HealthCheckHttpCode`：String 列表；`HealthCheckDomain`：String。

最短局部结构示例（占位符，非完整模板）：

```json
"HealthCheckConfig": {
  "HealthCheckEnabled": true,
  "HealthCheckType": "Http",
  "HttpCheckMethod": "GET",
  "HealthCheckConnectPort": "<检查端口>",
  "HealthCheckUrl": "<检查路径>"
}
```

### 参数关联（AssociationProperty）

- 既有资源选择类参数应按 ROS 参数规范设置 `AssociationProperty`，常用官方标识：VPC ID → `ALIYUN::ECS::VPC::VPCId`；可用区 → `ALIYUN::ECS::ZoneId`；交换机 → `ALIYUN::VPC::VSwitch::VSwitchId`；证书 → `ALIYUN::CAS::Certificate::CertificateId`。交换机参数可用 `AssociationPropertyMetadata` 绑定 `RegionId`/`ZoneId`/`VpcId` 联动筛选。取值与元数据格式以官方参数关联文档为准。

### 模板编写通用约束

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref`/`Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。修改既有模板时，保留用户指定命名及未授权改动的参数、Outputs、Metadata 与无关资源属性；本节资源类型范围仅适用于本次涉及的资源，不据此删除既有非目标资源。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标不同，不得合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，不自行启用未要求的扩展能力；本节介绍的可选能力按需启用并写明条件。
- 必需但未确认的字段应查询目标地域/版本的官方 schema；无法确认时在交付中明确说明。
- 交付前离线校验 JSON 结构与必填属性，并分别核对引用目标：`Ref` 的目标须为已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 的目标须为已声明资源的合法属性，不得指向参数或伪参数；不调用云 API。

### 适用范围与官方来源

- 本节仅覆盖模板生成与离线校验所需的产品知识；私网/公网、IPv4/双栈、可用区数量、空组与否、单组/多组、会话保持与否等属于场景选择，不是产品全局限制。此类交付仅证明模板生成与离线校验；库存、配额、权限、证书有效性、部署与运行时健康需另行验证，不宣称已验证。
- 官方来源：
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup
  - https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener
  - 参数关联：https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/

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
