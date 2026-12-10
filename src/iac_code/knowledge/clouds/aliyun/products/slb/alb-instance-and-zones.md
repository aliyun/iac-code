# ALB 实例与可用区选择

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。本页用于决定 `ALIYUN::ALB::LoadBalancer` 与 `DATASOURCE::ALB::Zones` 的实例、网络与可用区选择；监听和后端设计分别见 [ALB 监听与路由](knowledge://clouds/aliyun/products/slb/alb-listener-and-rule.md) 和 [ALB 后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-server-group-and-health-check.md)。

ALB 面向 HTTP、HTTPS、QUIC 应用层流量，适合内容路由、重写或云原生 Ingress 网关；需要四层转发或更低延迟时应回到主入口比较 NLB 与 CLB。产品定位见 [什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)。

## 何时采用与查找顺序

- 先确认前端协议、路由能力和证书需求，再确定 VPC、可用区、地址版本与实例规格，最后设计监听、规则与服务器组；不要先抄属性再反推架构。
- 同栈创建 `ALIYUN::ALB::LoadBalancer` 适合需要独立生命周期、独立网络位置或独立规格的入口。存量实例继续承载业务、本次只新增监听或规则时，用参数接收已有 `LoadBalancerId`，不要重复创建实例。
- `DATASOURCE::ALB::Zones` 用于模板执行时查询目标地域可用的 ALB 可用区，输出 `ZoneIds` 与 `Zones`。地域、账号权限或库存可能变化时优先使用该数据源，不把历史列表当作永久枚举。`RefreshOptions` 常见取值为 `Always`、`Never`，完整语义见 [ROS ALB Zones 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。

## 可用区与网络依赖

- `VpcId` 决定 ALB 所属专有网络；VPC、可用区与交换机 ID 通过参数或上游资源引用，不在模板中写死真实云资源 ID。
- `ZoneMappings` 每项用 `ZoneId` 与 `VSwitchId` 描述一个可用区，二者必须对应；交换机须属于 `VpcId` 指定的 VPC 并位于该可用区。常规容灾通常选择至少两个不同可用区，少数本地地域存在单可用区例外，部署前按目标地域核对。
- 实例域名只能通过 `Fn::GetAtt` 从 `ALIYUN::ALB::LoadBalancer` 取 `DNSName`；`Ref` 返回 `LoadBalancerId`。不要从监听或规则取 `DNSName`，也不要用常量域名代替输出。

## 地址、版本与计费

- `AddressType` 常用 `Intranet` 或 `Internet`，首字母大写。私网实例不附加公网 EIP、`AllocationId` 或带宽包相关属性；公网能力按业务入口选择并核对完整 schema。
- `LoadBalancerEdition` 常用 `Basic`、`Standard`、`StandardWithWaf`，按转发容量与 WAF 需求选择；不要把示例规格当成全部可选版本。
- 按量计费时填写 `LoadBalancerBillingConfig.PayType: PostPay`。计费结构缺失会导致校验失败，不要假设默认计费方式。
- `AddressIpVersion` 常用 `IPv4` 与 `DualStack`。双栈会引入地址规划与后端兼容问题，仅在明确需要 IPv6 入口时选择。
- `DeletionProtectionEnabled` 为布尔属性。生产入口或删除代价高的环境显式设为 `true`，临时环境可按策略保持默认。

## 易错边界

- ALB 不使用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 等字段；两套资源体系和字段不兼容。
- 可用区与交换机错配、交换机不属于目标 VPC、可用区不支持 ALB，都会在部署阶段失败；模板生成阶段不能宣称已核验库存或配额。
- 复用已有实例时，须确认传入的 `LoadBalancerId` 与后续服务器组、证书和协议兼容。

官方定义见 [ROS ALB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer) 与 [ROS ALB Zones 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。
