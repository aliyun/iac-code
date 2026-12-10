# 规划 NLB 实例与网络

本文是[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)的 NLB 实例专题，覆盖 `ALIYUN::NLB::LoadBalancer` 的同栈创建与 `DATASOURCE::NLB::LoadBalancer` 的既有实例查询。

## 何时采用

- 业务只需四层转发且要求超高性能、自动弹性或保留客户端源 IP 时选 NLB；需要七层路由、重写或重定向时选 ALB。
- 公网入口用 `AddressType: Internet`，VPC 内私网入口用 `Intranet`；双栈需求评估 `AddressIpVersion: DualStack`，IPv4 取 `Ipv4`。

## 同栈创建依赖

- `ALIYUN::NLB::LoadBalancer` 必填 `VpcId`、`AddressType` 与 `ZoneMappings`。每个映射项必填 `ZoneId` 和 `VSwitchId`，交换机须属于目标 VPC 且位于该可用区，每个可用区只绑定一个交换机；多可用区容灾通常至少两个映射项，具体数量按目标 ROS schema 与地域可用区支持确定。
- 公网场景按需配置 `ZoneMappings[].AllocationId`（弹性公网 IP）和 `BandwidthPackageId`（共享带宽包）；私网 `Intranet` 实例不要添加这些公网地址字段。
- 计费配置在 `LoadBalancerBillingConfig.PayType`，按量付费常见取值 `PostPay`，其他取值以官方资源定义为准。删除保护用 `DeletionProtectionConfig.Enabled`，取字符串 `"true"` / `"false"`，不是布尔值；需要说明原因时可同对象填写 `Reason`。`CrossZoneEnabled` 与 `TrafficAffinityEnabled` 为可选布尔属性，分别控制跨可用区分发与流量亲和，仅在对应需求明确时声明。
- 同栈引用用 `Fn::GetAtt` 读取 `LoadBalancerId`、`DNSName`、`VpcId`、`AddressType`、`AddressIpVersion`、`ZoneMappings` 等输出；实例域名只能从实例的 `DNSName` 获取，完整输出列表以官方资源定义为准。

## 复用已有实例

- 只查询既有实例、不新增或修改资源时，改用 `DATASOURCE::NLB::LoadBalancer`：以 `LoadBalancerId` 指定目标实例（数据源 schema 摘录列为可选字符串，其他部署模式的条件必选项按官方数据源定义核对），用 `Fn::GetAtt` 读取 `VpcId`、`DNSName`、`AddressType`、`AddressIpVersion`、`ZoneMappings`、`LoadBalancerStatus` 等属性，把已有实例属性交给后续资源或输出，避免硬编码。
- `RefreshOptions` 控制栈更新时的数据源刷新策略，常见取值 `Always` / `Never`；完整定义见官方数据源文档。
- 复用已有 VPC、交换机、EIP 或证书时，通过参数或既有引用传入标识，不写真实云资源 ID。常用 `AssociationProperty` 为 `ALIYUN::ECS::VPC::VPCId`、`ALIYUN::ECS::ZoneId`、`ALIYUN::VPC::VSwitch::VSwitchId` 和 `ALIYUN::CAS::Certificate::CertificateId`；可用 `AssociationPropertyMetadata` 按 VPC 和可用区筛选交换机。

## 易错边界

- 实例地址版本属性为 `AddressIpVersion`，服务器组为 `AddressIPVersion`，大小写不同；IPv4 取值均为 `Ipv4`，不要照抄 ALB 常见的 `IPv4`。
- 私网实例误配公网地址字段、交换机与 VPC 或可用区不匹配、`DeletionProtectionConfig.Enabled` 误写布尔值，都会导致创建或校验失败。
- 调整地址类型或可用区映射前，先确认对监听和后端拓扑的影响；未覆盖的实例级开关（如 `ModificationProtectionConfig`）以官方实例 schema 为准，不在本文展开。

官方来源：[NLB 产品概述](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/) · [ROS ALIYUN::NLB::LoadBalancer](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-loadbalancer) · [ROS DATASOURCE::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)
