# ALB 实例与可用区规划

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 新建七层入口：同栈创建 `ALIYUN::ALB::LoadBalancer`，网络与交换机由参数传入。
- 复用已有实例：不创建实例资源，监听与规则通过参数接收 `LoadBalancerId`，避免重复建实例。
- 只需要可用区信息：用 `DATASOURCE::ALB::Zones` 只读查询，把结果作为 `ZoneMappings` 的选区依据或输出给调用方。

ALB 是面向 HTTP、HTTPS、QUIC 的应用层负载均衡，也是阿里云的云原生 Ingress 网关（[什么是 ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)）。四层 TCP/UDP 场景改用 NLB 或 CLB，见主入口的产品对比。

## 实例依赖与会改变设计的属性

- 官方属性表中必填：`VpcId`、`AddressType`、`LoadBalancerEdition`、`ZoneMappings`、`LoadBalancerBillingConfig`（其中 `PayType` 必填，按量付费为 `PostPay`）。
- `AddressType` 取 `Internet` 或 `Intranet`，首字母大写，不能沿用 CLB 的小写写法。私网实例不要附加 `AllocationId`、EIP 或 `BandwidthPackageId`；`BandwidthPackageId` 仅在 `AddressType: Internet` 时有效。
- `ZoneMappings` 每项填 `ZoneId` 与该可用区的 `VSwitchId`，交换机须属于同一 VPC。官方属性表要求至少两个可用区；个别地域可用区数量不足时，按目标地域实际支持核对，不要断言所有地域都能凑齐两区。
- `LoadBalancerEdition` 常见取值 `Basic`、`Standard`、`StandardWithWaf`，需要 WAF 防护集成时选 `StandardWithWaf`，完整定义见官方资源页。版本会限制后端能力：连接优雅中断仅标准版和 WAF 增强版支持，基础版不支持（见 [后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-backend-health.md)）。
- 可选且影响设计的字段：`AddressIpVersion`（规范写法 `IPv4`，双栈用 `DualStack`；已核对的 ROS 实现也接受 `Ipv4` 别名）、`AddressAllocatedMode`（`Fixed`、`Dynamic`，私网场景常用 `Dynamic`，默认值随版本变化）、`DeletionProtectionEnabled`（布尔，默认 `false`）。
- 不要使用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId`，ALB 没有这些字段。

## 可用区数据源怎么取

- `DATASOURCE::ALB::Zones` 输出 `ZoneIds`（可用区 ID 列表）和 `Zones`（详情列表，含 `ZoneId`、`LocalName`）。查询结果只说明可用区支持情况，不代表库存、配额或可部署性已核验。
- `RefreshOptions` 决定资源栈更新时是否重新查询：`Never`（默认）从不刷新，`Always` 每次更新都重新查询；官方 schema 的 AllowedValues 即这两项。调用方明确指定取值时按其指定填写。
- 数据源与实例资源相互独立：只声明数据源不会创建实例，实例的 `ZoneMappings` 仍需显式给出交换机。

## 输出与引用

- `Ref` 返回实例 ID；`DNSName` 只能用 `Fn::GetAtt` 从实例获取，不能写成常量，也不是监听的属性。
- 同栈依赖用 `Ref` / `Fn::GetAtt` 建立；跨栈复用已有实例、交换机、证书时用参数接收标识。

## 易错边界

- 交换机与可用区不匹配、或交换机不在实例 VPC 内，是创建失败的常见原因。
- 把可用区查询结果直接当作实例已就绪的证据；数据源成功不等于实例创建成功。
- 用 CLB 的字段名或地址类型大小写套写 ALB。

## 来源

- [什么是应用型负载均衡 ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)
- [ALIYUN::ALB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- [DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
