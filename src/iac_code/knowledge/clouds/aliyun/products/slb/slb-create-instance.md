# 创建和复用 CLB 实例

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

本页展开经典型 CLB 实例的同栈创建与只读查询；字段依据 [ALIYUN::SLB::LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-loadbalancer)、[DATASOURCE::SLB::LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-slb-loadbalancer) 和 [什么是传统型负载均衡 CLB](https://help.aliyun.com/zh/slb/classic-load-balancer/product-overview/what-is-clb/)。

## 何时采用

- 由 ROS 栈管理实例生命周期时，用 `ALIYUN::SLB::LoadBalancer` 创建；监听、默认后端附件和虚拟服务器组都依赖其 `LoadBalancerId`。
- 已有实例只需要读取现状时，用 `DATASOURCE::SLB::LoadBalancer` 查询，不要为了取属性另建实例；在已有实例上配置监听或后端时，用无默认值参数引用实例 ID。
- VPC、交换机、后端和 HTTPS 证书等外部资源 ID 通过参数或资源引用表达，不硬编码。
- 经典型 CLB 与 ALB/NLB 的属性层级、必填性和返回属性不同；确认产品后不要用相似产品或 API/SDK 文档推断本资源。

## 操作决策

- `AddressType` 取小写 `internet`（公网，默认）或 `intranet`（私网）；业务要求私网时显式选择 `intranet`。
- `AddressIPVersion` 取小写 `ipv4` 或 `ipv6`；地址版本要求明确时显式配置。
- VPC 型实例用 `VpcId` 选择 VPC，`VSwitchId` 指定交换机；VPC 部署时 `VSwitchId` 必填，交换机须属于目标 VPC。
- `MasterZoneId` 与 `SlaveZoneId` 按主备可用区和地域支持选择；`LoadBalancerSpec` 常见示例包括 `slb.s1.small`、`slb.s2.small` 等，完整规格与地域支持以官方 schema 为准。
- `InstanceChargeType` 常见示例包括 `PayBySpec`、`PayByCLCU`；公网实例可用 `InternetChargeType` 选择计费方式，常见示例为 `paybytraffic`、`paybybandwidth`，并按需设置 `Bandwidth`（Mbps，最小 1）。
- `LoadBalancerName` 为 1~80 字符；创建时 `Tags` 最多 5 个。`DeletionProtection` 为 Boolean；`ModificationProtectionStatus` 取 `NonProtection` 或 `ConsoleProtection`，启用只读时可配套 `ModificationProtectionReason`。
- CLB 资源不使用 `PayType`、`Duration`、`PricingCycle` 作为输入字段；`PayType` 仅作为返回属性，不要从 ECS 计费字段推断 CLB 输入。

## 查询与输出

- `DATASOURCE::SLB::LoadBalancer` 的 `LoadBalancerId` 必填，`RefreshOptions` 可取 `Always` 或 `Never`；常见返回属性包括 `AddressType`、`AddressIpVersion`、`BackendServers`、`ListenerPortsAndProtocol`、`VpcId`、`VSwitchId`。
- 注意拼写差异：数据源返回 `AddressIpVersion`，资源返回 `AddressIPVersion`。
- `Ref` 返回实例 ID；`Fn::GetAtt` 常用 `LoadBalancerId`、`IpAddress`、`NetworkType`、`AddressType`、`VpcId`、`VSwitchId`、`LoadBalancerSpec`。CLB 没有 ALB 专属的 `DNSName` 返回属性。
- 未覆盖字段与版本差异以目标 ROS 版本的官方 schema 为准。
