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

NLB（网络型负载均衡）是四层负载均衡，涉及 3 个资源类型；监听直接绑定实例与服务器组，不使用 ALB Listener 的 `DefaultActions`/`ForwardGroup` 转发机制：

- `ALIYUN::NLB::LoadBalancer`：创建实例，声明 VPC、可用区与交换机归属
- `ALIYUN::NLB::ServerGroup`：配置服务器组、后端协议与健康检查（`HealthCheckConfig`）
- `ALIYUN::NLB::Listener`：配置监听，通过 `LoadBalancerId` 与 `ServerGroupId` 直接引用实例和服务器组

确需说明监听结构时用占位逻辑 ID 给最短局部示例；实际生成模板时应替换为用户指定或经用户确认的命名，不得沿用示例名称：

```json
"MyListener": {
  "Type": "ALIYUN::NLB::Listener",
  "Properties": {
    "LoadBalancerId": {"Ref": "MyLoadBalancer"},
    "ServerGroupId": {"Ref": "MyServerGroup"},
    "ListenerProtocol": "TCPSSL",
    "ListenerPort": {"Ref": "ListenerPortParam"},
    "CertificateIds": [{"Ref": "CertificateIdParam"}]
  }
}
```

### 引用关系与网络归属

- Listener 通过 `LoadBalancerId` 与 `ServerGroupId` 建立关联，通常以 `Ref` 指向本模板中已声明的 NLB 实例与服务器组资源；服务器组与实例归属同一 VPC。
- LoadBalancer 与 ServerGroup 均需 `VpcId` 确定归属 VPC；两者使用同一 VPC 时必须引用同一个已声明参数或资源，保持网络边界一致。
- 可用区与交换机通过 LoadBalancer 的 `Properties.ZoneMappings`（列表）归属到实例：每一项为配置对象，必填 `ZoneId` 与 `VSwitchId`，交换机必须属于该可用区和实例所在的同一 VPC。最短占位示例：

```json
"ZoneMappings": [
  { "ZoneId": "<可用区>", "VSwitchId": "<该可用区交换机>" }
]
```

- 常规部署跨多个可用区容灾；`ZoneMappings` 条目数的上下限存在版本差异（旧 metadata 为 2..3，较新 runtime 为 1..10 并注明少数地域仅支持单可用区），不要写死永久范围，生成前按目标地域与 schema 版本核验。
- 私网实例（`AddressType=Intranet`）无需公网 EIP（`AllocationId`）或带宽包（`BandwidthPackageId`）等公网侧配置；公网实例字段以官方 schema 为准。
- 复用既有网络与证书时，将 VPC、可用区、交换机、证书 ID 参数化为无默认值的必填参数，不把真实云 ID 写入模板；按 ROS 参数规范设置 `AssociationProperty` 与 `AssociationPropertyMetadata` 实现控制台联动过滤，常用取值：VPC → `ALIYUN::ECS::VPC::VPCId`（Metadata：`RegionId`）、可用区 → `ALIYUN::ECS::ZoneId`（Metadata：`RegionId`）、交换机 → `ALIYUN::VPC::VSwitch::VSwitchId`（Metadata：`RegionId`、`ZoneId`、`VpcId`，即按所属 VPC 与可用区联动过滤）、证书 → `ALIYUN::CAS::Certificate::CertificateId`。

### 常用字段与条件约束

属性层级以目标 ROS 官方 schema 为准：区分资源 `Properties` 顶层属性、嵌套配置对象（如 `LoadBalancerBillingConfig`、`DeletionProtectionConfig`、`HealthCheckConfig`）与列表项（如 `ZoneMappings` 各项、`Servers`、`CertificateIds`）；不得凭字段名或 OpenAPI/SDK 参数推断 ROS 层级。

`ALIYUN::NLB::LoadBalancer`：
- 必填 `VpcId:String`、`AddressType:String`（`Internet`/`Intranet`）、`ZoneMappings:List`。
- `AddressIpVersion` 当前 metadata 版本枚举为 `Ipv4`/`DualStack`，大小写与 ALB 不同，不要照搬（勿写成 `IPv4`）。
- `LoadBalancerType` 使用小写 `network`。
- 计费为嵌套配置对象：`LoadBalancerBillingConfig.PayType` 可用 `PostPay`。
- `DeletionProtectionConfig.Enabled` 是 String（如 `"true"`/`"false"`），不能套用 ALB 的 `DeletionProtectionEnabled:Boolean`。
- `CrossZoneEnabled`、`TrafficAffinityEnabled` 为 Boolean 可选开关，有明确要求时再配置。
- `Ref` 返回实例 ID；`Fn::GetAtt` 可获取 `LoadBalancerId`、`DNSName`。`DNSName`（实例域名）只属于 LoadBalancer 且只能通过 `Fn::GetAtt` 获得，不要向 Listener 或 ServerGroup 获取。

`ALIYUN::NLB::ServerGroup`：
- 必填 `VpcId:String`、`ServerGroupName:String`；`ServerGroupName` 必须显式提供，不是带默认值的可选字段。
- `ServerGroupType` 支持 `Instance`/`Ip`；后端协议 `Protocol` 支持 `TCP`/`UDP`/`TCPSSL`，应按与监听协议的配对结果显式写出，不依赖隐含默认值；`Scheduler` 为可选调度算法，枚举 `Rr`/`Wrr`/`Sch`/`Tch`/`Qch`，用户未明确要求时不必配置。
- `AddressIPVersion`（`IP` 全大写）的字段拼写与 LoadBalancer 的 `AddressIpVersion` 不同，勿混写。
- `AnyPortEnabled`（全端口转发）、`PreserveClientIpEnabled`（保留客户端源 IP）、`PersistenceEnabled`（会话保持）为 Boolean 可选能力，仅在用户明确要求时启用。
- 后端成员配置在 `Servers` 嵌套列表；允许先创建未绑定成员的服务器组，后端另行挂载。
- `Ref` 返回组 ID；`Fn::GetAtt` 可获取 `ServerGroupId`。

`ALIYUN::NLB::Listener`：
- 必填 `ListenerProtocol`、`LoadBalancerId`、`ServerGroupId`（单服务器组转发形态）；较新 runtime 另有 `ServerGroupTuples` 多服务器组能力，不要据单组形态断言 NLB 不支持多组，需要时核验目标官方 schema。
- `ListenerProtocol` 为 `TCP`/`UDP`/`TCPSSL`；单端口监听 `ListenerPort` 为 Integer，范围 1..65535；较新版本支持 `ListenerPort=0` 配合 `StartPort`/`EndPort` 表达端口范围，不能写成 NLB 永远禁止端口 0，使用前核验目标地域 schema。
- `Enable`、`ProxyProtocolEnabled` 为 Boolean；`IdleTimeout` 为 Integer，范围 1..900（秒），长连接场景按业务要求显式设置空闲超时，勿依赖隐含默认值。
- `Ref` 返回监听 ID；`Fn::GetAtt` 可获取 `ListenerId`、`ListenerPort`。

### 协议配对与证书引用

- 监听协议必须与服务器组 `Protocol` 配对：`TCP` 监听配 `TCP` 组；`UDP` 监听配 `UDP` 组；`TCPSSL` 在监听层终止 TLS、解密后以明文 TCP 转发到后端时，服务器组 `Protocol` 选 `TCP`。配对要落在两个资源上：监听侧写 `ListenerProtocol`、服务器组侧写 `Protocol`，两处都显式给出；只写监听协议而让服务器组取默认值，容易造成前后端协议不一致。
- `TCPSSL` 监听必须配置 `CertificateIds`：证书 ID 字符串列表，列表项通常为 `{"Ref": "<证书参数>"}`，引用上传到阿里云数字证书管理服务（SSL Certificates Service）的证书；证书 ID 应由模板必填参数或已声明的证书资源提供，不写死真实证书 ID，也不使用 ALB Listener 的 `Certificates` 对象列表结构。证书有效性与配额不属于离线模板校验范围。

### 健康检查（ServerGroup 的 Properties.HealthCheckConfig）

NLB 健康检查配置在服务器组而不是 Listener 上（与 CLB 的 Listener 级 `HealthCheck` 不同），完整路径为 `ALIYUN::NLB::ServerGroup` → `Properties.HealthCheckConfig`：

- `HealthCheckEnabled:Boolean`，显式开启健康检查时置为 `true`，不依赖隐含默认值。
- `HealthCheckType` 枚举 `Tcp`/`Http`（大小写与服务器组 `Protocol` 的 `TCP` 等写法不同，勿混用）。
- `Http` 类型使用 `HealthCheckUrl`（检查路径）、`HttpCheckMethod`（如 `GET`）、`HealthCheckConnectPort`；字段名与 ALB 的 `HealthCheckProtocol`/`HealthCheckPath`/`HealthCheckMethod` 不同，不能混用。
- 所查 metadata 快照将 `HttpCheckMethod` 标为必填：做 `Http` 检查时应显式写出方法，不依赖隐含默认值；不能据此声称 `Tcp` 检查也必须配置 HTTP 方法。
- `HealthCheckConnectPort:Integer` 范围 0..65535，`0` 表示沿用后端服务器端口，是有效语义而非无效值；需要专用检查端口时显式填写非零端口。
- `HealthCheckConnectTimeout:Integer` 1..300；`HealthCheckInterval:Integer` 1..50；`HealthyThreshold`/`UnhealthyThreshold:Integer` 2..10；`HealthCheckHttpCode` 为 String 列表；`HealthCheckDomain:String`，具体取值查官方文档。

### 常见差异与易错点

- 关联方式：NLB 监听直接以 `ServerGroupId` 引用服务器组；ALB 监听通过 `DefaultActions` 的 `ForwardGroup` 转发，两者结构不可混用。
- 删除保护：NLB 是 `DeletionProtectionConfig.Enabled`（String）；ALB 是 `DeletionProtectionEnabled`（Boolean）。
- IP 版本字段：LoadBalancer 为 `AddressIpVersion`，ServerGroup 为 `AddressIPVersion`，拼写不同，枚举大小写以各自官方 schema 为准。
- 证书引用：NLB TCPSSL 用 `CertificateIds` 字符串列表；ALB 用 `Certificates` 对象列表。
- 健康检查：NLB 在 ServerGroup 的 `HealthCheckConfig`（`HealthCheckType`/`HealthCheckUrl`/`HttpCheckMethod`/`HealthCheckConnectPort`）；ALB 为 `HealthCheckProtocol`/`HealthCheckPath`/`HealthCheckMethod`；CLB 的健康检查在 Listener 级。

### 通用模板规则

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 可以引用已声明资源、已声明参数或受支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不能合并理解。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（全端口、会话保持、端口范围监听、多服务器组等）仅在用户明确要求且目标 schema 支持时配置。
- 修改既有模板时，保留未授权改动的参数、Outputs、Metadata 与无关资源属性。
- 任务必需但本页未确认的字段应查询目标资源类型的官方 ROS schema 或官方文档；无法确认时明确说明不确定性，不要猜测。

### 查询顺序与校验失败处理

生成或修改 NLB 模板时按以下顺序取证，不要凭字段名或 OpenAPI/SDK 参数推断 ROS 层级：

1. 先查本页 NLB 各小节的字段、枚举与范围；命中即按本页标注的层级书写。
2. 模板结构与参数写法查共享规范页：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 原生模板结构、内置函数、`DependsOn`）、[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（Parameters、`AssociationProperty`、Label、分组）；产品归属或选型不明时查 [产品导航](knowledge://clouds/aliyun/products/index.md)。
3. 本页未覆盖、标注版本差异或与需求冲突的字段，查对应资源类型的官方文档（见下方来源）或官方 schema 后再落笔；仍无法确认时在交付说明中写明不确定项与需核验的目标 schema，不要猜测填值。
4. 离线校验失败时，先按错误信息定位到具体资源与属性路径，依次核对属性层级（`Properties` / 嵌套配置对象 / 列表项）、枚举拼写与大小写、值类型（String 与 Boolean、Integer 与 String 之别）与引用目标是否已声明，再修正重试；同一错误重复出现说明依据不足，应回到第 3 步取证，而不是继续试错。

### 适用条件与官方来源

- 本节 NLB 字段、枚举与数值范围摘自阿里云 ROS 官方文档索引快照（检索于 2026-07-23）及对应受控资源 metadata，字段行为绑定该快照版本，不代表已查询最新线上 API；未覆盖字段、枚举变更或 schema 冲突应在生成前按目标地域与版本复核。
- 地址类型、IP 版本、付费方式、可用区数量、服务器组类型、是否绑定后端成员、监听数量等具体选择属于单个模板的场景决策，不是 NLB 的产品级通用限制，应按用户需求确定。
- 本页知识用于模板生成与离线语法/schema 校验；通过离线校验不代表库存、配额、权限、证书有效性、部署与运行时健康已验证，相关能力需在真实环境另行确认。
- 官方来源：
  - ALIYUN::NLB::LoadBalancer：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer
  - ALIYUN::NLB::ServerGroup：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup
  - ALIYUN::NLB::Listener：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener
  - ROS 参数 AssociationProperty 与 AssociationPropertyMetadata：https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/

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
