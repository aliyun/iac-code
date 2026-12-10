# ALB 实例与监听配置

面向 `ALIYUN::ALB::LoadBalancer`、`ALIYUN::ALB::Listener` 与 `DATASOURCE::ALB::Zones` 的选型、依赖与操作决策。返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- ALB 面向 HTTP、HTTPS、QUIC 等应用层负载场景，适合复杂业务路由、微服务与云原生入口；需要 L4 极致性能或保留客户端源 IP 时优先评估 NLB，简单通用场景可评估 CLB。[什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)
- 创建实例前可用 `DATASOURCE::ALB::Zones` 查询目标地域可用区，输出 `ZoneIds` 与 `Zones`；`RefreshOptions` 取 `Always` 或 `Never`，控制堆栈更新时的数据源刷新策略。[DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)

## 实例与网络

- `ALIYUN::ALB::LoadBalancer` 用 `VpcId` 选择 VPC；`ZoneMappings` 至少两项，每个列表项成对填写 `ZoneId` 与位于该可用区且属于该 VPC 的 `VSwitchId`，不要把字段提升到 `Properties` 顶层。[ROS ALB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- 地址与规格用 `AddressType`（`Intranet`/`Internet`）、`AddressIpVersion`（`IPv4`/`DualStack`）与 `LoadBalancerEdition`（`Basic`/`Standard`/`StandardWithWaf`）选择；按量计费写 `LoadBalancerBillingConfig.PayType: PostPay`。
- 公网 `AddressAllocatedMode: Fixed` 场景才涉及 `AllocationId`；`Dynamic` 与私网实例不要主动添加该字段。`DualStack`、公网固定地址与 EIP 的完整组合先核对目标 schema。
- `DeletionProtectionEnabled` 是布尔属性；实例 ID 可用 `Ref` 或 `Fn::GetAtt` 读取，`DNSName` 只能用 `Fn::GetAtt` 获取。

## 监听与默认转发

- `ALIYUN::ALB::Listener` 依赖 `LoadBalancerId`，`ListenerPort` 为 1–65535 的整数。本文覆盖 `HTTP` 与 `HTTPS` 前端协议；产品能力支持 QUIC，完整 ROS 枚举以目标 schema 为准。[ROS ALB Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- HTTPS 监听在 `Certificates` 列表项内用 `CertificateId` 引用证书，可配合 `ALIYUN::CAS::Certificate::CertificateId` 参数关联已有证书；`Http2Enabled` 仅 HTTPS 适用，HTTP 监听不得声明这两个条件字段。
- 默认转发写 `DefaultActions[].Type: ForwardGroup`，目标组 ID 位于 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。同栈服务器组可用 `Ref` 或 `Fn::GetAtt` 取 `ServerGroupId`，复用已有组时通过参数传入 ID。
- `IdleTimeout` 为 1–3600 秒；`GzipEnabled` 按需启用。`RequestTimeout` 的类型与范围未在本文依据中确认，使用前查询目标 schema。

## 复用已有资源还是同栈创建

- 同栈创建：监听的 `LoadBalancerId` 引用本模板声明的实例；服务器组选择见 [ALB 服务器组与健康检查](knowledge://clouds/aliyun/products/slb/alb-server-group.md)。
- 复用已有实例、交换机或证书：用参数接收真实 ID 并在引用处使用 `Ref`，不要把 `vpc-`、`vsw-`、`lb-`、`cert-` 等云资源 ID 写成字面量。
- 只增加监听或规则时，可复用已有实例与监听；创建新实例时先用可用区数据源或既有参数确认 `ZoneMappings`。

## 容易踩的坑

- `Certificates` 是列表、`CertificateId` 是列表项字段；`DefaultActions`、`ForwardGroupConfig`、`ServerGroupTuples` 依次为列表、对象、列表，不能合并或跳过层级。
- `AllocationId` 不是通用公网字段；`ZoneMappings` 只填一个可用区不满足约束，`ZoneId` 与 `VSwitchId` 必须逐项对应。

## 官方来源

- [什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)
- [ROS ALB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- [ROS ALB Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- [DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
- [证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)
