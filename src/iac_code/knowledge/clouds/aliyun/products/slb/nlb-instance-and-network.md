# NLB 实例与网络规划

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

网络型负载均衡 NLB 是新一代四层负载均衡，支持 TCP/UDP/TCPSSL，具备超高性能与自动弹性能力，适合超高性能、极低延迟和保留客户端源 IP 的场景（[什么是网络型负载均衡 NLB](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)）。本页覆盖 `ALIYUN::NLB::LoadBalancer` 的实例与网络决策；监听、后端和健康检查见 [配置 NLB 监听、后端与健康检查](knowledge://clouds/aliyun/products/slb/nlb-listener-and-backend.md)。

## 实例与网络前提

`ALIYUN::NLB::LoadBalancer` 必填 `VpcId`、`AddressType` 和 `ZoneMappings`：

- `AddressType` 取 `Internet` 或 `Intranet`。私网接入用 `Intranet`；公网地址场景才选择 `ZoneMappings[].AllocationId` 与 `BandwidthPackageId`。
- 每个 `ZoneMappings` 项填写 `ZoneId` 与 `VSwitchId`，交换机须属于目标 VPC 且位于该可用区；映射数量按目标地域的可用区支持和容灾要求确定。
- 地址版本字段为 `AddressIpVersion`，取 `Ipv4` 或 `DualStack`；注意这里是 `Ipv4`，与 ALB 的 `IPv4` 拼写不同。
- 按量计费用 `LoadBalancerBillingConfig.PayType: PostPay`。
- 删除保护 `DeletionProtectionConfig.Enabled` 取字符串 `"true"` 或 `"false"`，不是布尔值；`CrossZoneEnabled`、`TrafficAffinityEnabled` 才是可选布尔属性。
- 同栈监听用 `Fn::GetAtt` 取实例输出的 `LoadBalancerId`；对外接入域名用 `DNSName`。

来源：[ALIYUN::NLB::LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer)。

## 复用网络还是同栈创建

- 复用已有 VPC、可用区和交换机时，通过参数接收 ID，并可用 `AssociationProperty` 做选择约束：常用 `ALIYUN::ECS::VPC::VPCId`、`ALIYUN::ECS::ZoneId`、`ALIYUN::VPC::VSwitch::VSwitchId`；`AssociationPropertyMetadata` 可按 VPC 和可用区筛选交换机。
- 复用证书时通过参数接收证书 ID，常用 `ALIYUN::CAS::Certificate::CertificateId`。
- 实例与监听、后端在同一栈内统一管理生命周期时，同栈创建实例并用 `Fn::GetAtt` 传递 ID；只读取既有实例时改用 `DATASOURCE::NLB::LoadBalancer`，见 [查询与复用已有 NLB 实例](knowledge://clouds/aliyun/products/slb/nlb-reuse-and-query.md)。

## 易错边界

- `ZoneMappings` 中的交换机与 VPC/可用区不匹配时，错误通常在实例创建阶段暴露；规划时先核对归属。
- `AllocationId` 与 `BandwidthPackageId` 是公网地址相关决策，不要在私网实例上照搬公网字段。
- `AddressIpVersion` 的取值和大小写是产品约束，跨 ALB/NLB 复制配置时必须逐项核对。
- 删除保护字段是字符串布尔值，不要写成 JSON boolean；需要关闭删除保护时按 `"false"` 传递。
