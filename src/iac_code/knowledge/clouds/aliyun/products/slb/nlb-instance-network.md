# 创建或复用 NLB 实例与网络规划

返回[负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时新建、何时复用

- 本栈创建并管理实例生命周期：用 `ALIYUN::NLB::LoadBalancer`。VPC、可用区与交换机通常复用已有资源，通过参数传入。
- 实例已由其他栈或控制台创建，本栈只需读取其属性（如 `VpcId`、`DNSName`）供其他资源或输出使用：用 `DATASOURCE::NLB::LoadBalancer`。数据源只做查询，不创建、不修改实例，生命周期仍由创建方管理；本栈其他资源（如监听）可引用查询到的 `LoadBalancerId`。

## 创建实例的关键约束

来源：[ALIYUN::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer)。

- 必填 `VpcId`、`AddressType`（`Internet` 或 `Intranet`）和 `ZoneMappings`。每个映射项必填 `ZoneId` 与 `VSwitchId`，交换机须属于目标 VPC 且位于该可用区。
- 可用区映射数量与地域和 schema 版本相关：历史资料同时存在 2–3 个与 1–10 个的记录，少数地域只有一个可用区。按目标地域支持数与容灾要求配置，常规部署优先多可用区，不要把单一场景的数量推广为产品全局限制。
- 地址版本字段拼写为 `AddressIpVersion`（`Ipv4` 或 `DualStack`），与服务器组的 `AddressIPVersion` 大小写不同，不能互换，也不要从 ALB 字段复制。
- `LoadBalancerType` 取 `network`；按量计费用 `LoadBalancerBillingConfig.PayType: PostPay`。
- 删除保护 `DeletionProtectionConfig.Enabled` 是字符串 `"true"`/`"false"`，不要写成 ALB 的布尔属性 `DeletionProtectionEnabled`；`CrossZoneEnabled` 与 `TrafficAffinityEnabled` 才是布尔属性。
- 私网（`Intranet`）实例通常不配置公网 EIP、`ZoneMappings[].AllocationId` 或 `BandwidthPackageId`；公网附加网络字段按需求与目标 schema 确认。
- `Ref` 返回 `LoadBalancerId`；实例域名用 `Fn::GetAtt` 取 `DNSName`，只能从实例资源读取。

## 复用网络与证书的参数写法

常用 `AssociationProperty`：`ALIYUN::ECS::VPC::VPCId`、`ALIYUN::ECS::ZoneId`、`ALIYUN::VPC::VSwitch::VSwitchId`、`ALIYUN::CAS::Certificate::CertificateId`。可用 `AssociationPropertyMetadata` 按 VPC 和可用区筛选交换机。外部标识一律参数化，不在模板中写入真实云资源 ID 或证书 ID。

## 查询已有实例（DATASOURCE::NLB::LoadBalancer）

来源：[DATASOURCE::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)。

- `LoadBalancerId` 是可选过滤属性。要定位特定实例时显式传入调用方提供的实例 ID，不要省略后依赖隐式匹配；不传时的查询行为与其他条件必选项按官方资源定义核对，不据摘录推断。
- `RefreshOptions` 可选，控制栈更新时数据源资源的刷新策略，允许值 `Always`、`Never`；默认值与完整语义以官方资源定义为准。
- 输出经 `Fn::GetAtt` 读取。已核对的常用输出包括 `VpcId`、`DNSName`、`AddressType`、`AddressIpVersion`、`ZoneMappings`、`LoadBalancerStatus`、`LoadBalancerName`；这只是部分常用值，完整输出列表以官方资源文档为准。
- 易错边界：实例状态输出是 `LoadBalancerStatus`，可用区与交换机信息在 `ZoneMappings` 中。不要凭 ALB/CLB 经验或记忆写 `Status`、`ZoneId`、`VSwitchId` 等未出现在该资源输出列表中的名称。

## 易错边界

- 交换机所在可用区与 `ZoneId` 不一致，或交换机不属于目标 VPC，是创建失败的常见原因。
- 数据源查询成功只说明实例属性可读，不代表后端服务健康。
