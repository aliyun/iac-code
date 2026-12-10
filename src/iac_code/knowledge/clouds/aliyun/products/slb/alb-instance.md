# ALB 实例创建与可用区选择

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

ALB 面向 HTTP/HTTPS/QUIC 应用层流量，提供基于内容的路由、重写/重定向与 WAF 集成，是阿里云官方的云原生 Ingress 网关（[什么是 ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)）。四层 TCP/UDP 需求改用 CLB 或 NLB。

## 先查可用区：DATASOURCE::ALB::Zones

创建实例前查询目标地域支持 ALB 的可用区，再据此填写 `ZoneMappings`，避免选到不支持的可用区。它是数据源，不创建云资源。

- `RefreshOptions` 可选，取值 `Always`、`Never`，控制栈更新时数据源的刷新策略；完整语义见官方定义。
- 输出 `ZoneIds`、`Zones`，用 `Fn::GetAtt` 获取。

来源：[ROS DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。

## 创建实例：ALIYUN::ALB::LoadBalancer

必填 Properties：`VpcId`、`AddressType`、`LoadBalancerEdition`、`ZoneMappings`、`LoadBalancerBillingConfig`。

- `AddressType`：`Intranet`（私网）或 `Internet`（公网），首字母大写；CLB 的小写 `internet`/`intranet` 写法不适用于 ALB。私网实例不附加 `AllocationId`、公网 EIP 或带宽包；`BandwidthPackageId` 仅在 `AddressType: Internet` 时有效。
- `LoadBalancerEdition`：常见取值 `Basic`、`Standard`、`StandardWithWaf`，完整取值以官方资源定义为准。需要 WAF 集成选 `StandardWithWaf`；连接优雅中断等能力仅标准版/WAF 增强版支持（见[后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-backends.md)）。
- `ZoneMappings`：每项必填 `ZoneId` 与 `VSwitchId`，交换机须属于 `VpcId` 且位于对应可用区。ROS 属性表要求至少指定两个可用区、每区一个交换机；少数本地地域存在单可用区例外，目标地域要求以官方文档核验，不要一律断言两区。
- 计费写在 `LoadBalancerBillingConfig.PayType`（必填），按量付费为 `PostPay`；不要提升为顶层 `PayType`，也不要套用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId`。
- `AddressIpVersion`：常用 `IPv4`（规范写法，`Ipv4` 别名同样有效）或 `DualStack`（双栈），完整取值以官方资源定义为准。`AddressAllocatedMode` 支持 `Fixed`、`Dynamic`，默认行为可能随实例版本不同，需要时核对目标版本文档。
- `DeletionProtectionEnabled`：布尔，默认 `false`，需要删除保护时显式开启。

输出：`Fn::GetAtt` 可取 `LoadBalancerId`、`DNSName`；`Ref` 返回实例 ID。`DNSName` 是实例域名，属于 LoadBalancer 而非 Listener。

来源：[ROS LoadBalancer 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)。

## 复用已有资源与同栈创建

- 同栈创建：下游资源用 `Ref`/`Fn::GetAtt` 引用实例；VPC、交换机、可用区等外部 ID 通过参数输入，不写死真实云资源 ID。
- 复用已有实例：以参数接收实例 ID，不再创建 LoadBalancer。参数可用 `AssociationProperty` 关联控制台选择，常用映射：VPC 用 `ALIYUN::ECS::VPC::VPCId`、可用区用 `ALIYUN::ECS::ZoneId`、交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`，并可用 `AssociationPropertyMetadata` 按 VPC 和可用区筛选交换机（[参数关联说明](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)）。

## 易错边界

- 混用 CLB 字段（`LoadBalancerSpec`、小写 `AddressType`）或把 `PayType` 提升为顶层属性，均不符合 ALB 资源定义。
- 交换机与可用区不匹配、目标可用区不支持 ALB 或无库存是常见部署失败原因；模板校验不核验库存、配额与网络事实，部署前另行确认。
