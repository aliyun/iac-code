# 创建 ALB 实例并规划可用区

[返回主参考](knowledge://clouds/aliyun/products/slb/slb.md)

ALB 面向 HTTP、HTTPS、QUIC 应用层流量，适合复杂业务路由、弹性伸缩和云原生 Ingress；仅需要四层透传、UDP 或超低延迟时，先评估 NLB/CLB。[什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)

## 何时新建或复用实例

- 本资源栈负责入口生命周期时，创建 `ALIYUN::ALB::LoadBalancer`；入口由其他栈或团队维护时，通过参数传入已有 `LoadBalancerId`，不要为了监听或规则重建共享实例。
- 创建前先确定 `VpcId`、`AddressType`、`LoadBalancerEdition` 和计费。公网入口用 `Internet`，VPC 内部互访用 `Intranet`；取值首字母大写，不能沿用 CLB 的小写写法。按量付费常见写法为 `LoadBalancerBillingConfig.PayType: PostPay`。
- `LoadBalancerEdition` 常见示例包括 `Basic`、`Standard`、`StandardWithWaf`，按性能、路由能力和 WAF 需求选择；基础版对 HTTPS 健康检查的限制见[服务器组与健康检查](knowledge://clouds/aliyun/products/slb/alb-server-group.md)。
- `AddressIpVersion` 区分 IPv4 与双栈，常见写法为 `IPv4`、`Ipv4`、`DualStack`，其中 `IPv4` 是规范写法；`AddressAllocatedMode` 常见示例为 `Fixed` 与 `Dynamic`。两者解决地址版本与分配行为两个不同问题，不能互相替代，默认值以目标 schema 为准。
- 生产入口建议开启布尔属性 `DeletionProtectionEnabled`；临时验证环境可按清理策略关闭。私网实例不要为了补全字段而添加 `AllocationId`、`BandwidthPackageId` 等公网地址或带宽属性。

## 可用区与网络依赖

- 每个 `ZoneMappings` 项填写目标可用区的 `ZoneId` 和该可用区内的 `VSwitchId`；交换机必须属于实例 `VpcId`。常规地域用至少两个不同可用区获得可用区级容灾，本地地域可能有特殊要求，部署前按目标地域规则核对。
- `DATASOURCE::ALB::Zones` 用于查询目标地域可用区，输出 `ZoneIds` 与 `Zones`，列表项包含 `ZoneId`、`LocalName`，可用于生成或核对 `ZoneMappings`。更新数据源时的 `RefreshOptions` 常见取值为 `Always` 或 `Never`。[Zones 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
- 可用区数据源不保证当前账号、规格和时间内有库存；实际部署仍需核对 VPC、交换机、配额和计费条件。

## 引用与易错边界

- 同栈引用时，`Ref` 返回实例 ID，`Fn::GetAtt` 可取 `LoadBalancerId` 与 `DNSName`。`DNSName` 属于 LoadBalancer，不是 Listener 属性，不能写成固定字符串。
- ALB 不使用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId`；实例版本和可用区分别由 `LoadBalancerEdition` 与 `ZoneMappings` 表达。
- 模板引用正确不代表库存、配额或网络归属已经满足，部署前须另行核验。

## 官方资料

- [ROS ALB 实例](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- [ROS ALB 可用区数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
- [什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)
