# 创建 NLB 实例与网络规划

返回 [NLB 配置要点](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 需要新建 NLB，或随栈管理实例的网络、地址与计费属性时，使用 `ALIYUN::NLB::LoadBalancer`。
- 已有实例只读查询、或只需新增服务器组与监听时，改用 `DATASOURCE::NLB::LoadBalancer`，见[查询并复用已有 NLB 实例](knowledge://clouds/aliyun/products/slb/nlb-reuse-instance.md)。
- 按业务暴露方式选择 `AddressType`：`Internet` 提供公网地址，`Intranet` 仅在 VPC 内访问。NLB 定位为新一代四层负载均衡，单实例可达到 1 亿并发连接。[什么是 NLB](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)

## 依赖与网络

- 必填 `VpcId`、`AddressType` 与 `ZoneMappings`。每个 `ZoneMappings` 项填写 `ZoneId` 与 `VSwitchId`，交换机必须属于目标 VPC 且位于该可用区：

```json
"ZoneMappings": [
  { "ZoneId": "<可用区>", "VSwitchId": "<该可用区内属于同一 VPC 的交换机>" }
]
```

- 常规容灾部署会跨多个可用区；映射条目数随目标地域能力与 schema 版本变化，不写死固定范围，部署前按官方资源文档核对。
- 私网实例（`AddressType: Intranet`）不需要公网 EIP 或带宽包配置；公网实例按规划处理 `ZoneMappings[].AllocationId` 与 `BandwidthPackageId`，具体条件以官方 schema 为准。
- 复用已有 VPC、可用区与交换机时，通过参数接收 ID，不把真实云 ID 写进模板。常用控制台联动属性：VPC 用 `ALIYUN::ECS::VPC::VPCId`，可用区用 `ALIYUN::ECS::ZoneId`，交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`；交换机参数可用 `AssociationPropertyMetadata` 的 `RegionId`、`ZoneId` 与 `VpcId` 联动筛选。[参数关联说明](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)

## 实例形态与保护

- 地址版本字段为 `AddressIpVersion`，常见取值 `Ipv4` 与 `DualStack`；拼写与服务器组的 `AddressIPVersion` 不同。
- 按量计费写在嵌套对象 `LoadBalancerBillingConfig.PayType`，常见取值 `PostPay`。
- 删除保护写在 `DeletionProtectionConfig.Enabled`，值为字符串 `"true"` 或 `"false"`；不要套用 ALB 的布尔属性 `DeletionProtectionEnabled`。
- `CrossZoneEnabled` 与 `TrafficAffinityEnabled` 为可选布尔属性，仅在跨可用区转发或流量亲和有明确要求时配置。
- 同栈创建时，实例 ID 与域名分别用 `Fn::GetAtt` 取 `LoadBalancerId` 与 `DNSName`；`DNSName` 只属于实例资源，不要向 Listener 或 ServerGroup 获取。

## 易错边界

- 交换机与可用区、VPC 不匹配会导致实例创建失败；先核对 `ZoneId`、`VSwitchId` 与 `VpcId` 的归属关系。
- 可用区数量和地域支持存在版本差异；不要把某一个快照范围当作通用部署保证。
- 把实例与服务器组配置到不同 VPC 会破坏常规网络边界；跨 VPC 或特殊组网前先核对官方网络约束。
- 用新建实例代替数据源做只读查询，会造成重复资源。

## 官方入口

- [ROS ALIYUN::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer)
- [NLB 产品概述](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)
- [ROS 参数关联说明](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)
