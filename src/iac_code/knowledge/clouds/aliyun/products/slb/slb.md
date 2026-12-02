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

适用：L7 应用入口与基于内容的路由（前端 `HTTP`/`HTTPS`/`QUIC`）。常用 4 个资源类型：`ALIYUN::ALB::LoadBalancer`（实例）、`ALIYUN::ALB::ServerGroup`（服务器组与健康检查）、`ALIYUN::ALB::Listener`（监听与默认转发）、`ALIYUN::ALB::Rule`（监听下的条件转发规则，仅在需要转发规则时使用）。资源关系：Listener 通过 `LoadBalancerId` 挂到实例，Rule 通过 `ListenerId` 挂到监听；监听默认动作与 Rule 转发动作都通过 `ForwardGroupConfig.ServerGroupTuples` 引用 ServerGroup。命中规则的流量按 `RuleActions` 转发，未命中任何规则的流量走监听 `DefaultActions`。本节为已核对的常用字段摘要而非完整 schema。

### LoadBalancer 常用字段

- 必填顶层 Properties：`VpcId:String`、`AddressType:String`、`LoadBalancerEdition:String`、`ZoneMappings:List`、`LoadBalancerBillingConfig:Map`。
- `AddressType` 取 `Intranet` 或 `Internet`（首字母大写），不能套用 CLB 的小写 `internet/intranet`。私网入口选 `Intranet`，不附加 `AllocationId`、公网 EIP 或带宽包。
- 版本属性名是 `LoadBalancerEdition`，枚举 `Basic`/`Standard`/`StandardWithWaf`；不要缩写成 `Edition`（生成模板时的常见错误）。
- `Properties.ZoneMappings[]` 每项必填 `ZoneId` 与 `VSwitchId`；通常使用至少两个不同可用区、每区一个交换机；少数本地地域存在单可用区例外，不得把“必须两区”写成所有地域的绝对约束。
- `Properties.LoadBalancerBillingConfig.PayType` 必填，按量付费为 `PostPay`。
- 常用可选属性：`DeletionProtectionEnabled:Boolean`（默认 `false`）、`AddressIpVersion`（`IPv4`/`Ipv4`/`DualStack` 均为有效写法，`IPv4` 为规范写法）、`AddressAllocatedMode`（`Fixed`/`Dynamic`，默认值与 IP 模式行为随版本差异，按目标版本核验，不据单一场景推断）。
- 不要使用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 等字段。
- 输出：`Ref` 返回实例 ID；`LoadBalancerId`、`DNSName` 用 `Fn::GetAtt` 获取。`DNSName` 是 LoadBalancer 的属性（不是 Listener 属性），不能写成固定字符串。

### ServerGroup 常用字段

- 必填 `ServerGroupName:String`、`HealthCheckConfig:Map`；`Properties.HealthCheckConfig.HealthCheckEnabled:Boolean` 必填。
- `ServerGroupType` 取 `Instance`/`Ip`/`Fc`；`Instance`/`Ip` 类型应配置 `VpcId` 且与 ALB 同 VPC；`Fc` 的后端协议仅 HTTP。
- `Protocol` 支持 `HTTP`/`HTTPS`/`gRPC`/`GRPC`（两种 gRPC 写法均为当前实现接受）。前后端协议配对：HTTP 后端可对应 HTTP/HTTPS/QUIC 前端，HTTPS 后端对应 HTTPS 前端，gRPC 后端对应 HTTPS/QUIC 前端。
- 健康检查字段均在 `Properties.HealthCheckConfig` 下：`HealthCheckProtocol`（HTTP/HTTPS/TCP/gRPC/GRPC）、`HealthCheckPath`（以 `/` 开头）、`HealthCheckConnectPort:Integer`（0..65535，默认 0 表示使用后端端口）、`HealthCheckInterval`（1..50）、`HealthCheckTimeout`（1..300）、`HealthyThreshold`/`UnhealthyThreshold`（2..10）。必须使用完整名称，`Interval`/`Timeout` 不是此处的字段别名。HTTP 健康检查的 `HealthCheckCodes` 为 `http_2xx` 等类别列表，该类别规则不能推广至所有协议；gRPC 健康检查使用其专用状态码字符串或区间。
- `Scheduler` 支持 `Wrr`/`Wlc`/`Sch`/`Uch`。
- 会话保持是独立嵌套 Map，启用开关完整路径为 `Properties.StickySessionConfig.StickySessionEnabled:Boolean`，不能提升为 `Properties` 的直接属性。
- 服务器成员不在 ServerGroup 属性内配置，可先创建空组；成员绑定由单独的 `ALIYUN::ALB::BackendServerAttachment` 负责。不使用 CLB 的 `VServerGroupId`、`BackendServerPort` 顶层字段。
- 输出：`Ref` 返回组 ID；`ServerGroupId` 可用 `Fn::GetAtt` 获取。

### Listener 常用字段

- 必填 `LoadBalancerId:String`、`ListenerProtocol:String`、`ListenerPort:Integer`（1..65535）、`DefaultActions:List`。前端协议支持 `HTTP`/`HTTPS`/`QUIC`，不是 TCP/UDP。
- 监听默认转发：`Properties.DefaultActions[]` 项 `Type=ForwardGroup`，`ForwardGroupConfig.ServerGroupTuples[]` 每项 `ServerGroupId` 指向服务器组。当前 ROS Listener 的默认动作结构不声明 `Weight`，不要把 Rule 的加权结构误放入监听默认动作（生成模板时的常见错误）。
- HTTPS 监听需要 `Certificates` 列表，列表项用 `CertificateId` 引用证书（证书在前端监听终结 TLS，其余项字段以目标版本官方 schema 为准）；`Http2Enabled:Boolean` 仅 HTTPS 相关场景使用。
- 健康检查在 ServerGroup 上配置，Listener 没有 CLB 式 `HealthCheck` 字段。
- 输出：`Ref` 返回监听 ID；`ListenerId` 可用 `Fn::GetAtt` 获取。

### Rule 常用字段（条件转发）

- `ALIYUN::ALB::Rule` 必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions`、`RuleActions`；`ListenerId` 通过 `Ref` 指向已声明的 Listener 资源。
- `Priority:Integer` 范围 1..10000，同一监听内唯一，数值越小优先级越高。
- 路径条件：`Properties.RuleConditions[]` 项 `Type=Path`，完整路径 `Properties.RuleConditions[].PathConfig.Values` 为路径字符串列表。本页已核对 Path 条件；其他条件类型以目标版本官方 schema 为准。
- 转发动作：`Properties.RuleActions[]` 项 `Type=ForwardGroup`、`Order:Integer`（1..50000），完整路径 `Properties.RuleActions[].ForwardGroupConfig.ServerGroupTuples[]` 每项含 `ServerGroupId`（指向服务器组）与 `Weight`：单组时 `Weight` 缺省为 100，多组时必须为每组显式提供整数 `Weight`（0..100）。该加权多组结构仅属于 Rule，与监听默认转发字段不同。
- `Properties.Direction:String` 取 `Request` 或 `Response`，与 `RuleActions` 同层，不属于 `RuleActions` 列表项；请求路由使用 `Request`。
- 输出：`RuleId` 已核对可用；不宣称 `RuleIds` 在所有版本可用，其他输出以目标版本 attributes schema 为准。

最短局部示例（占位符，非完整模板）：

```json
"RuleConditions": [{"Type": "Path", "PathConfig": {"Values": ["<路径>"]}}],
"RuleActions": [{"Type": "ForwardGroup", "Order": "<整数>",
  "ForwardGroupConfig": {"ServerGroupTuples": [
    {"ServerGroupId": {"Ref": "<服务器组逻辑ID>"}, "Weight": "<整数，单组可缺省>"}]}}]
```

### 归属与易错差异

| 能力 | 归属位置 | 关键差异 |
|------|----------|----------|
| 监听默认转发 | `Listener.Properties.DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId` | 默认动作结构不声明 `Weight`；未命中规则的流量走此处 |
| 条件/加权转发 | `Rule.Properties.RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`/`.Weight` | 多组须显式 `Weight`（0..100），受 `Priority` 排序 |
| 证书 | HTTPS `Listener.Properties.Certificates[].CertificateId` | 在前端监听终结 TLS，不在 ServerGroup/Rule |
| 后端健康检查 | `ServerGroup.Properties.HealthCheckConfig` | 不在 Listener，无 CLB 式 `HealthCheck` 字段 |

### 通用模板约束

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref`/`Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- 引用规则（两者合法目标不同，不得合并）：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。
- 最小属性原则：仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如会话保持、HTTP2、`Direction`）可以介绍，但须说明启用条件，仅在用户要求或场景需要时启用。
- 任务必需但未确认的字段应查询目标版本官方 schema/文档（如 GetResourceType），无法确认时明确说明；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 外部 ID（VPC、交换机、可用区、证书等）应参数化，不写入真实云资源 ID；网络输入参数可按官方规范设置 `AssociationProperty`/`AssociationPropertyMetadata`（可选元数据，取值规范见官方参数关联文档）。资源依赖用 `Ref`/`Fn::GetAtt` 建立，属性输出不得写成固定字符串。

### 查询顺序与适用边界

- ALB 字段先查本节；未覆盖属性、能力变化或校验错误应查询目标版本官方 schema（如 GetResourceType）或官方文档，不得全局禁止文档检索。
- ROS 模板结构与参数规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 本页知识用于模板生成与离线校验，不证明库存、配额、证书权限、可部署性或运行时健康；网络输入是否实际同 VPC、可用区库存、证书/配额/计费事实需在真实部署前另行核验。示例中的私网、Standard、HTTP 后端等是场景选择，不是 ALB 全部能力的限制。

### 官方来源

- LoadBalancer：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer
- ServerGroup：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup
- Listener：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener
- Rule：https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule
- 参数关联：https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/

以上为常用字段摘要，非完整 schema；版本差异与未覆盖属性以目标版本官方文档为准。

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
