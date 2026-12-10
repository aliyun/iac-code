# 规划 ALB 实例与可用区

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。本专题整理 `ALIYUN::ALB::LoadBalancer` 与 `DATASOURCE::ALB::Zones` 的采用时机、网络依赖和易错边界。

## 何时采用

- ALB 适合 HTTP、HTTPS、QUIC 等应用层流量、复杂业务路由和云原生 Ingress 网关场景，产品定位见[什么是应用型负载均衡 ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)；仅需要四层转发或超高性能、极低延迟时，先在产品入口评估 NLB 或 CLB。
- 需要为新的监听、转发规则和服务器组建立完整拓扑时同栈创建实例；已有实例的地域、VPC、地址、版本与计费均满足要求时复用实例，监听侧改为接收 `LoadBalancerId`，不重建实例或改变既有地址。
- 仅当可用区选择需要栈内发现时创建 `DATASOURCE::ALB::Zones`；地域、`ZoneId` 与 `VSwitchId` 已由外部流程确定时直接参数化，不为查询而引入数据源。

## 依赖与操作决策

- 实例用 `VpcId` 选择专有网络。`ZoneMappings` 每个列表项填写 `ZoneId` 与 `VSwitchId`，交换机须属于该 VPC 且位于对应可用区；多可用区是常见容灾形态，映射数量按目标地域支持与容灾要求核对，个别本地地域存在单可用区例外，不把“至少两个可用区”写成全局规则。
- `AddressType` 使用 `Internet` 或 `Intranet`，注意大小写。私网实例不附加 `AllocationId`、公网 EIP 或带宽包字段；公网地址、EIP 与带宽字段先核对目标版本 [ROS 实例定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)。
- `AddressIpVersion` 常用 `IPv4` 或 `DualStack`，使用双栈前确认 VPC、交换机与后端地址能力。`LoadBalancerEdition` 在 `Basic`、`Standard`、`StandardWithWaf` 间按性能与 WAF 防护需求选择。
- 按量计费填 `LoadBalancerBillingConfig.PayType: PostPay`；`DeletionProtectionEnabled` 为布尔属性，默认 `false`，仅在部署策略要求防误删时显式开启。`AddressAllocatedMode` 支持 `Fixed` 与 `Dynamic`，是否显式设置及默认值按目标 schema 核验。
- `Ref` 返回 `LoadBalancerId`；`DNSName` 用 `Fn::GetAtt` 从实例获取，不是监听属性，也不能写成固定域名。
- `DATASOURCE::ALB::Zones` 只查询数据，不创建或修改 ALB 资源；可用输出包括 `ZoneIds` 与 `Zones`。`RefreshOptions` 常见值为 `Always` 或 `Never`，控制栈更新时是否刷新，完整语义以[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)为准，查询结果不能跨地域复用。

## 复用已有资源与同栈创建

- 同栈创建时，监听通过 `Ref` 或 `Fn::GetAtt` 引用实例；VPC、交换机、可用区等外部 ID 参数化或引用既有资源，不写固定云资源 ID。
- 复用已有可用区或交换机时，先用数据源或参数确认 `ZoneId`，再绑定对应 `VSwitchId`；固定地域和固定交换机场景可直接参数化。
- 用户已明确可用区或交换机映射时逐项保留；动态查询结果与预置值冲突时，先核对地域、刷新策略与交换机归属，再做一次针对性调整。

## 易错边界

- 在 ALB 实例中套用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 或小写地址类型。
- `ZoneMappings` 漏写 `ZoneId` 或 `VSwitchId`，把不同可用区的交换机放入同一映射项，或使用不属于目标 VPC 的交换机。
- `ZoneIds` 只是可用区清单，不能替代 `ZoneMappings` 的完整映射结构；未核对目标地域能力就硬编码 `ZoneId`。

## 官方参考

- [ALIYUN::ALB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- [DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
