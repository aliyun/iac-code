# 规划 ALB 实例与可用区

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

## 何时采用

- ALB 面向 HTTP、HTTPS、QUIC 等应用层流量，适合内容路由、弹性入口和云原生网关场景；仅做 TCP/UDP 四层分发时优先评估 NLB 或 CLB。依据：[ALB 产品概述](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)。
- 模板需要管理实例生命周期时，声明 `ALIYUN::ALB::LoadBalancer`，并在同栈创建监听、服务器组等配套资源。
- 只新增监听或规则而复用已有实例时，不重复创建实例；用参数传入实例 ID，并由监听的 `LoadBalancerId` 引用。已有实例的地域、可用区和协议能力需部署前另行核对。

## 实例规划

- `ALIYUN::ALB::LoadBalancer` 必填 `VpcId`、`AddressType`、`LoadBalancerEdition`、`ZoneMappings` 和 `LoadBalancerBillingConfig.PayType`。依据：[ROS LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)。
- `AddressType` 使用 `Internet` 或 `Intranet`，不要套用 CLB 的小写枚举。私网实例未要求公网能力时，不要额外添加公网地址相关字段。
- `LoadBalancerEdition` 支持 `Basic`、`Standard`、`StandardWithWaf`，按路由能力、规格和 WAF 需求选择；地域与版本差异以资源 schema 为准。
- `LoadBalancerBillingConfig.PayType` 为必填嵌套字段；按量付费使用 `PostPay`。
- `AddressIpVersion` 接受 `IPv4`、`Ipv4`、`DualStack`，规范写法为 `IPv4`。`AddressAllocatedMode` 支持 `Fixed`、`Dynamic`；依赖默认值时先查询目标版本 schema。
- `DeletionProtectionEnabled` 是布尔属性，默认 `false`。仅在明确需要删除保护时设置，避免无意阻止栈删除。

## 可用区与交换机

- `ZoneMappings` 的每个列表项填写 `ZoneId` 与 `VSwitchId`，用于把 ALB 部署到指定可用区；列表最多 5 项。交换机须属于目标 VPC 并位于对应可用区。
- 常规容灾部署至少规划两个不同可用区；目标地域可用区不足或本地地域存在单可用区例外时，先核对实例创建指南和目标 ROS schema，不要把“必须两个可用区”写成所有地域的通用强制规则。
- `DATASOURCE::ALB::Zones` 可查询目标地域可用区，输出 `ZoneIds` 和 `Zones`。`RefreshOptions` 支持 `Always` 或 `Never`，按更新时是否重新查询选择。依据：[ROS ALB Zones 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。
- 数据源只解决可用区发现；交换机、库存和实际网络关系仍应通过参数提供并在部署前核验，不要把查询结果伪装成交换机 ID。

## 引用与输出

- 同栈实例可通过 `Ref` 取实例 ID，也可用 `Fn::GetAtt` 取 `LoadBalancerId` 和 `DNSName`。
- `DNSName` 属于 LoadBalancer 输出，不属于 Listener；不要把监听或规则输出写成固定域名。

## 易错边界

- 不要把 CLB/SLB 的 `MasterZoneId`、`SlaveZoneId`、`LoadBalancerSpec` 等字段用于 ALB。
- VPC、交换机、证书等外部 ID 应参数化；模板中的引用关系不证明库存、配额、网络连通或权限已经可用。
- 监听、健康检查、转发规则和成员绑定都不是 LoadBalancer 的顶层字段，应分别声明对应资源。
