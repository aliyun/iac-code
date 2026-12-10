# ALB 实例与路由配置

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用与组合顺序

ALB 面向 HTTP、HTTPS、QUIC 等应用层流量，适合需要内容路由、证书卸载、重写重定向或云原生 Ingress 网关能力的场景；只需要 TCP/UDP 四层转发时，回主入口比较 NLB 与 CLB。参见 [什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)。

同栈创建时，先确定 `ALIYUN::ALB::LoadBalancer` 的 VPC、可用区和交换机，再创建 `ALIYUN::ALB::ServerGroup`；`ALIYUN::ALB::Listener` 引用实例并在默认动作中引用服务器组；需要细分流量时再用 `ALIYUN::ALB::Rule` 引用监听。复用已有实例、服务器组、监听或证书时，把对应 ID 做成参数并只引用 ID，不要为建立关系重复创建资源；模板中不要硬编码真实云资源 ID。

## ALIYUN::ALB::LoadBalancer

创建 ALB 实例。`VpcId` 选择专有网络；`ZoneMappings` 是可用区与交换机映射，每一项用 `ZoneId` 和 `VSwitchId` 指定；常规多可用区地域按 ROS 资源要求至少两个可用区，每个可用区仅一个交换机，交换机须属于该 VPC。目标地域可用区能力特殊时，先结合地域与可用区说明及目标 schema 确认，不把两可用区写成所有地域的运行时前提。地址类型用 `AddressType` 在 `Internet` 与 `Intranet` 之间选择，取值大小写须与 schema 一致；实例版本用 `LoadBalancerEdition` 选择，常见示例包括 `Basic`、`Standard`、`StandardWithWaf`；地址版本用 `AddressIpVersion` 常见选择 `IPv4` 或 `DualStack`；地址分配模式用 `AddressAllocatedMode` 常见选择 `Fixed` 或 `Dynamic`。按量计费写在 `LoadBalancerBillingConfig.PayType`，例如 `PostPay`；删除保护用布尔属性 `DeletionProtectionEnabled`。私网实例不要按公网场景推断 EIP、带宽包或 `AllocationId` 附加条件，未确认前以官方 schema 为准。参见 [ALB 实例资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer) 与 [支持的地域与可用区](https://help.aliyun.com/zh/slb/application-load-balancer/supported-regions-and-zones)。

创建后可用 `Ref` 或 `Fn::GetAtt` 取 `LoadBalancerId`、`DNSName`、`VpcId`、`Arn` 等输出；`DNSName` 是实例域名，不是监听属性。不要把 CLB/SLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 字段套用到 ALB。

## DATASOURCE::ALB::Zones

当模板需要按地域发现可用区而不是由调用方传入时，使用 `DATASOURCE::ALB::Zones`。它只查询数据，不创建云资源；`RefreshOptions` 控制资源栈更新时的刷新策略，常见取值为 `Always` 或 `Never`。输出 `ZoneIds` 是可用区 ID 列表，`Zones` 是包含 `ZoneId`、`LocalName` 等信息的详情列表。为 `LoadBalancer.ZoneMappings` 选值时，仍要结合交换机可用性、目标地域能力与 ROS schema 中的可用区要求。参见 [ALB 可用区数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。

## ALIYUN::ALB::Listener

在实例上创建监听，开放 HTTP、HTTPS 或 QUIC 入口。必填 `LoadBalancerId` 指向目标实例；`ListenerProtocol` 只用于应用层协议，不能填 TCP 或 UDP；`ListenerPort` 为 1–65535 的整数。默认转发写在 `DefaultActions`，动作项 `Type` 为 `ForwardGroup`，服务器组 ID 位于 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`，可引用同栈 ServerGroup 的输出，也可传入已有服务器组 ID；Listener 默认动作不声明 `Weight`。

HTTPS 监听通过 `Certificates[].CertificateId` 引用实际证书，可使用 `ALIYUN::CAS::Certificate::CertificateId` 关联已有证书；`Http2Enabled` 等 HTTPS 相关属性不要用于 HTTP 监听。健康检查配置在 ServerGroup 的 `HealthCheckConfig`，不要复制 CLB 的 Listener 级 `HealthCheck` 字段。参见 [ALB 监听资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener) 与 [证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)。

## ALIYUN::ALB::Rule

在同一监听内按条件细分流量。依赖 `ListenerId`；`RuleName` 需满足资源命名约束，`Priority` 为 1–10000 的整数，同一监听内必须唯一，数值越小优先级越高。请求路由的 `Direction` 为 `Request`；响应方向规则须先核对目标 schema 是否支持。匹配条件写在 `RuleConditions`，例如路径条件使用 `Type: Path` 与 `PathConfig.Values`；动作写在 `RuleActions`，动作顺序用 `Order`（1–50000）控制，转发动作用 `Type: ForwardGroup` 和 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId` 指向服务器组。单一服务器组可不写 `Weight`，默认为 100；多个服务器组分流时需为每个组显式写整数 `Weight`，范围为 0–100。公开 ROS 文档和 ROS `GetResourceType` 都以 `Type` 命名条件项与动作项的类型字段。参见 [ALB 转发规则资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

## 易错边界

- 可用区、交换机、证书等外部 ID 应参数化；同栈资源用 `Ref` 或 `Fn::GetAtt` 建立依赖，输出属性不能写成常量字符串。
- Listener 的默认动作负责兜底转发，Rule 负责条件匹配后的细化转发；不要把 Rule 的 `Order` 或权重结构复制到 Listener 默认动作。
- 公网、私网、双栈、带宽包或 EIP 的条件随实例类型与版本变化；未在官方 schema 中确认前，不要推断附加条件。
