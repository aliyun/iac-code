# 规划 NLB 实例与网络

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用与依赖

- `ALIYUN::NLB::LoadBalancer` 适合由当前 ROS 栈创建并管理 NLB 生命周期：栈需要负责实例、网络归属、地址类型、可用区容灾和删除保护等配置。实例创建后才有可供监听引用的 `LoadBalancerId`。
- `DATASOURCE::NLB::LoadBalancer` 适合只读复用已有实例：栈需要读取 `VpcId`、`DNSName`、状态或可用区等属性，但不创建或修改该实例，见 [复用已有 NLB 与查询](knowledge://clouds/aliyun/products/slb/nlb-reuse-and-datasource-lookup.md)。
- 复用既有 VPC、可用区、交换机或证书时，优先用外部参数传入真实 ID，不在模板中硬编码云资源标识，也不设隐含默认值。

## 网络与地址决策

- 新建实例必填 `VpcId`、`AddressType` 与 `ZoneMappings`；`LoadBalancerType` 使用 `network`。`AddressType` 选 `Internet`（公网访问）或 `Intranet`（私网入口）。
- 每个 `ZoneMappings` 项填写 `ZoneId` 与 `VSwitchId`，交换机必须属于实例所在 VPC 且位于对应可用区。常规生产入口用多可用区提升容灾，单可用区仅在明确接受风险时使用；条目数量随地域与版本变化，按目标地域的可用区资源与容灾要求核对，不把某次场景的固定数量写成产品约束。
- 私网实例不需要公网 EIP、`ZoneMappings[].AllocationId` 或 `BandwidthPackageId`；公网场景按需选择后两者，不要把私网场景的选择误写成产品限制。
- `AddressIpVersion` 常见取值为 `Ipv4` 与 `DualStack`；双栈会影响地址规划、后端地址与安全组规则，无明确需求时保持 IPv4 更简单。注意该字段属于实例，而服务器组使用 `AddressIPVersion`，大小写与归属不能混用。

## 计费、保护与可选能力

- 按量计费写 `LoadBalancerBillingConfig.PayType`，常见值为 `PostPay`；计费形态影响成本与保留策略，应随业务保留期一起决策。
- 删除保护用 `DeletionProtectionConfig.Enabled`，取值为字符串 `"true"` 或 `"false"`；不要套用 ALB 的布尔属性 `DeletionProtectionEnabled`。
- `CrossZoneEnabled` 与 `TrafficAffinityEnabled` 为可选布尔属性，分别对应跨可用区分发与流量亲和；按容灾与时延目标显式选择，不默认开启。

## 复用与同栈创建选择

- 同栈创建时，实例与 `ALIYUN::NLB::ServerGroup` 使用同一 VPC；监听通过 `Fn::GetAtt` 取实例的 `LoadBalancerId` 关联，需要域名时取 `DNSName`，`Ref` 实例返回其 ID。监听写法见 [配置 NLB 监听、TLS 与客户端地址](knowledge://clouds/aliyun/products/slb/nlb-listener-tls-and-client-ip.md)。
- 复用已有网络时，选择类参数可按 ROS 参数规范使用 `AssociationProperty`：VPC → `ALIYUN::ECS::VPC::VPCId`，可用区 → `ALIYUN::ECS::ZoneId`，交换机 → `ALIYUN::VPC::VSwitch::VSwitchId`，证书 → `ALIYUN::CAS::Certificate::CertificateId`；交换机参数可用 `AssociationPropertyMetadata` 绑定区域、可用区和 VPC 做联动筛选。参数筛选不替代 VPC 与可用区一致性检查。

## 易错边界

- 不要从 ALB/CLB 复制实例字段、地址版本拼写或删除保护结构；NLB 使用自己的 `AddressIpVersion`、`DeletionProtectionConfig.Enabled` 等路径。
- 多可用区是可用性设计，不是所有地域的统一硬性数量；可用区数量、交换机库存与配额需在部署前按目标环境确认。

官方参考：[NLB 产品概述](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/) · [ROS NLB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer) · [参数关联](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)
