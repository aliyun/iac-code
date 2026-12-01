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

ALB 常用 4 个 ROS 资源类型：

- `ALIYUN::ALB::LoadBalancer`：创建 ALB 实例（网络、版本、计费）
- `ALIYUN::ALB::ServerGroup`：服务器组、后端协议与健康检查
- `ALIYUN::ALB::Listener`：监听与默认转发动作
- `ALIYUN::ALB::Rule`：监听下的内容转发规则，仅在需要按路径等内容条件分流或多服务器组加权时创建；默认流量全量转发到单一服务器组时无需 Rule

资源关系：一个 LoadBalancer 下可挂多个 Listener，一个 Listener 下可挂多条 Rule，规则只作用于所属监听；Listener 的默认转发与 Rule 的条件转发都通过 `ForwardGroupConfig.ServerGroupTuples` 项内的 `ServerGroupId` 指向 ServerGroup；Instance/Ip 类型的 ServerGroup 应与 LoadBalancer 使用同一 VPC。

模板参数规范（AssociationProperty、Label、参数分组）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)，ROS 原生模板通用最佳实践见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

### 模板编写通用约束

- 用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- 修改既有模板时，改动范围以用户要求为限：本节对各资源类型的字段、枚举与嵌套路径约束只适用于本次涉及的资源，不得据此删除或改写模板中既有的非目标资源、参数与用户元数据；用户指定的命名及未授权改动的部分必须原样保留。
- 引用规则按运算符分别说明，两者合法目标不同：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。
- 资源间依赖与 Outputs 属性值通过 `Ref` / `Fn::GetAtt` 建立：Listener 的 `LoadBalancerId`、Rule 的 `ListenerId`、`ServerGroupTuples` 的 `ServerGroupId` 均指向对应已声明资源；不得写成固定字符串或伪造常量（如 `DNSName` 应通过 `Fn::GetAtt` 从 LoadBalancer 获取）。
- VPC、交换机、可用区、证书等外部 ID 应参数化输入，不写入真实云资源 ID；可按 ROS 规范设置 `AssociationProperty` 与 `AssociationPropertyMetadata` 供控制台关联选择，常用映射：VPC ID 用 `ALIYUN::ECS::VPC::VPCId`，可用区用 `ALIYUN::ECS::ZoneId`，交换机 ID 用 `ALIYUN::VPC::VSwitch::VSwitchId`，证书 ID 用 `ALIYUN::CAS::Certificate::CertificateId`。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值（例如用户未提及会话保持时不写 `StickySessionConfig`）；本节介绍的可选能力仅在用户需要且满足其启用条件时配置。用户显式点名要求关闭某可选能力时属「用户要求」范围，可按其表述显式写入关闭开关（如 `Properties.StickySessionConfig.StickySessionEnabled: false`），此时无须再补充其他可选属性。
- `Outputs` 只声明任务要求的输出项，不额外增加未要求的输出；资源间已通过 `Ref` / `Fn::GetAtt` 建立引用时，不额外添加任务未要求的 `DependsOn` 等依赖声明。
- 本节只覆盖常用字段，不是完整 schema；任务需要但未覆盖或无法确认的属性，应查询目标版本官方 schema（如 ROS `GetResourceType`）或官方文档，仍无法确认时须明确说明，不得凭字段名或 API/SDK 参数推断 ROS 属性层级。
- 模板生成与离线校验不构成对库存、配额、证书权限、计费、网络事实、部署或运行时健康的核验；网络输入参数是否属于同一 VPC、目标可用区是否有 ALB 库存等，需在真实部署前另行验证。

### ALIYUN::ALB::LoadBalancer（ALB 实例）

- 必填顶层 Properties：`VpcId:String`、`AddressType:String`、`LoadBalancerEdition:String`、`ZoneMappings:List`、`LoadBalancerBillingConfig:Map`。
- 付费方式写在 `LoadBalancerBillingConfig` 配置对象内：`LoadBalancerBillingConfig.PayType` 必填，按量付费为 `PostPay`；不要提升为顶层 `PayType`，也不要套用 CLB（`ALIYUN::SLB`）的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 等字段。
- `AddressType` 枚举为 `Intranet`、`Internet`（首字母大写），与 CLB 的小写 `internet`/`intranet` 写法不同，不能混用。
- `LoadBalancerEdition` 枚举为 `Basic`、`Standard`、`StandardWithWaf`。
- `ZoneMappings` 每项必填 `ZoneId` 与 `VSwitchId`；通常使用至少两个不同可用区、每区一个交换机，但少数本地地域存在单可用区例外，目标地域的要求应按官方文档核验，不得声称所有地域一律要求两区。
- 常用可选属性：`DeletionProtectionEnabled:Boolean`（默认 `false`，任务要求显式设置时再写入）；`AddressIpVersion` 接受 `IPv4`、`Ipv4`、`DualStack`，`IPv4` 为规范写法，`Ipv4` 别名同样有效；`AddressAllocatedMode` 支持 `Fixed`、`Dynamic`，默认值与 IP 模式行为可能随实例版本不同，需要时按目标版本官方文档核验，不要凭旧版描述推断。
- 私网（`Intranet`）实例不应附加 `AllocationId`、公网 EIP 或带宽包。
- 输出：`Fn::GetAtt` 可获取 `LoadBalancerId`、`DNSName`；`Ref` 返回实例 ID。`DNSName` 是 LoadBalancer 的属性，不是 Listener 的属性。

### ALIYUN::ALB::ServerGroup（服务器组）

- 必填 Properties：`ServerGroupName:String`、`HealthCheckConfig:Map`，其中 `HealthCheckConfig.HealthCheckEnabled:Boolean` 必填。
- `ServerGroupType` 枚举为 `Instance`、`Ip`、`Fc`；`Instance`/`Ip` 类型应配置 `VpcId` 且与 ALB 实例同 VPC；`Fc` 类型的后端协议仅 HTTP。
- `Protocol`（后端协议）枚举为 `HTTP`、`HTTPS`、`gRPC`、`GRPC`（`gRPC`/`GRPC` 均为当前实现接受的写法）。前后端协议适配：HTTP 后端可对应 HTTP/HTTPS/QUIC 前端，HTTPS 后端对应 HTTPS 前端，gRPC 后端对应 HTTPS/QUIC 前端。
- 健康检查全部写在 `Properties.HealthCheckConfig` 嵌套 Map 内：HTTP 场景常用 `HealthCheckProtocol`、`HealthCheckPath`（以 `/` 开头）、`HealthCheckConnectPort:Integer`（0..65535，默认 0 表示使用后端服务器端口，具体取值以用户要求为准）、`HealthCheckCodes`（`http_2xx` 等类别字符串列表，仅适用于 HTTP 类健康检查，不能推广到所有协议）；`HealthCheckProtocol` 还接受 `HTTPS`、`TCP`、`gRPC`、`GRPC`，gRPC 健康检查使用其专用状态码字符串或区间。
- 数值范围：`HealthCheckInterval` 1..50，`HealthCheckTimeout` 1..300（必须使用完整属性名，`Interval`/`Timeout` 不是此处字段别名），`HealthyThreshold`/`UnhealthyThreshold` 2..10。
- `Scheduler` 枚举为 `Wrr`、`Wlc`、`Sch`、`Uch`。
- 会话保持是独立嵌套 Map，启用开关完整路径为 `Properties.StickySessionConfig.StickySessionEnabled:Boolean`，不能提升为 `Properties` 的直接属性。
- 不要套用 CLB 的 `VServerGroupId`、`BackendServerPort` 顶层字段；ServerGroup 本身不写成员列表，服务器成员绑定由单独的 BackendServerAttachment 资源负责，完整资源类型名以目标版本官方资源索引为准。
- 输出：`ServerGroupId`；`Ref` 返回服务器组 ID。

### ALIYUN::ALB::Listener（监听）

- 必填 Properties：`LoadBalancerId:String`（可用 `Ref` 引用已声明的 ALB 实例）、`ListenerProtocol:String`、`ListenerPort:Integer`（1..65535）、`DefaultActions:List`。
- `ListenerProtocol` 枚举为 `HTTP`、`HTTPS`、`QUIC`；ALB 不支持 TCP/UDP 监听，四层需求应选 CLB 或 NLB。
- HTTPS 监听必须配置 `Certificates` 列表，列表项通过 `CertificateId` 引用数字证书管理服务托管的证书；`Http2Enabled:Boolean` 仅 HTTPS 相关场景使用。
- 监听默认转发：`DefaultActions` 列表项 `Type=ForwardGroup`，`ForwardGroupConfig.ServerGroupTuples` 中每项 `ServerGroupId` 指向已声明的服务器组（可用 `Ref`）。当前 ROS Listener 的默认动作结构不声明 `Weight`，不要把 Rule 的加权结构误放入默认转发。
- 输出：`ListenerId`；`Ref` 返回监听 ID。

### ALIYUN::ALB::Rule（转发规则）

- 适用条件：仅在任务要求按路径等内容条件分流或多服务器组加权转发时创建 Rule；未命中任何 Rule 条件的流量走监听默认转发（`DefaultActions`），默认全量转发到单一服务器组的场景无需创建。
- 必填 Properties：`ListenerId`、`RuleName`、`Priority`、`RuleConditions`、`RuleActions`。`ListenerId` 指明规则挂载的监听，可用 `Ref` 引用已声明的 Listener 或来自输入参数；规则只作用于所属监听，不作用于整个实例。
- `Priority:Integer`，范围 1..10000，同一监听内必须唯一，数值越小优先级越高。
- 路径条件：`RuleConditions` 列表项 `Type=Path`，路径匹配值位于 `PathConfig.Values`（字符串列表）；受支持的具体路径匹配语法（如通配符写法）、其他条件类型与数量上限未在本节确证，编写前应查询官方文档。
- 转发动作：`RuleActions` 列表项 `Type=ForwardGroup`，含 `Order:Integer`（1..50000）；目标组位于 `ForwardGroupConfig.ServerGroupTuples`，每项 `ServerGroupId` 指向服务器组。权重规则：单一目标组时 `Weight` 可缺省（默认 100）；多个目标组必须为每组显式提供整数 `Weight`（0..100）。
- `Direction:String` 可为 `Request` 或 `Response`，是 `Properties` 下与 `RuleActions` 同层的属性，不属于 `RuleActions` 列表项；请求路由使用 `Request`。`Direction` 不在必填属性列表内，按上文「仅补充用户要求、必填或条件必填属性」的通用约束，任务未要求区分请求/响应方向时不写入该属性；仅当用户明确要求声明方向时才写入，请求方向取 `Request`。省略该属性时的默认行为未在本文确证，不要凭猜测描述成 `Request` 或 `Response`。
- 输出属性：以已核对的 `RuleId` 为准，不要假设复数形式（如 `RuleIds`）在所有版本可用；其余输出属性与 `Ref` 返回行为以目标版本官方 attributes schema 为准。

最短局部结构示例（仅含必填属性，未列出 `Direction` 等可选项；尖括号内均为占位符，使用时替换为实际逻辑 ID 与取值）：

```json
{
  "Type": "ALIYUN::ALB::Rule",
  "Properties": {
    "ListenerId": { "Ref": "<监听逻辑 ID>" },
    "RuleName": "<规则名>",
    "Priority": "<整数 1..10000>",
    "RuleConditions": [
      { "Type": "Path", "PathConfig": { "Values": ["<路径匹配值>"] } }
    ],
    "RuleActions": [
      {
        "Type": "ForwardGroup",
        "Order": "<整数 1..50000>",
        "ForwardGroupConfig": {
          "ServerGroupTuples": [
            { "ServerGroupId": { "Ref": "<服务器组逻辑 ID>" }, "Weight": "<整数 0..100；单组可省略，缺省 100>" }
          ]
        }
      }
    ]
  }
}
```

### 归属区分（易混淆）

- 监听默认转发 vs Rule 转发：默认流量走 Listener 的 `DefaultActions`（结构不含 `Weight`）；路径等条件流量走 Rule 的 `RuleActions`（多目标组加权必须显式提供 `Weight`）。两者都使用 `ForwardGroupConfig.ServerGroupTuples`，但字段结构不可互换。
- 证书归属：配置在 HTTPS Listener 的 `Certificates` 上（列表项用 `CertificateId`），不属于 LoadBalancer 或 ServerGroup。
- 后端健康检查归属：配置在 ServerGroup 的 `HealthCheckConfig` 上；ALB Listener 没有 CLB 式的 `HealthCheck` 字段。

### 适用条件与官方来源

- 上述枚举、取值范围与嵌套路径适用于 `ALIYUN::ALB::*` 资源的当前实现；私网、`Standard` 版本、HTTP 后端等场景取值只是相应场景的适用条件，不得推广为 ALB 全部能力的限制。
- 官方来源：
  - `ALIYUN::ALB::LoadBalancer`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer
  - `ALIYUN::ALB::ServerGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup
  - `ALIYUN::ALB::Listener`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener
  - `ALIYUN::ALB::Rule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule
  - AssociationProperty 参数关联：https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/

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
