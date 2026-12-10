# ALB 实例创建与可用区规划

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。新建 ALB 实例、为同栈或复用实例核对网络与可用区前提时使用本页；监听与路由见[监听与转发](knowledge://clouds/aliyun/products/slb/alb-routing.md)，后端与健康检查见[后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-health.md)。

## 何时采用 ALB

ALB 面向 HTTP、HTTPS、QUIC 等应用层负载场景，具备弹性及大规模应用层流量处理与复杂业务路由能力，与云原生服务深度集成，是阿里云官方云原生 Ingress 网关。纯 TCP/UDP 四层转发或极致四层性能场景改选 NLB/CLB，对比见主入口。[什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)

## 部署前先查可用区（DATASOURCE::ALB::Zones）

- 只读查询目标地域支持 ALB 的可用区，不创建资源。`Fn::GetAtt` 可取 `ZoneIds`（可用区 ID 列表）与 `Zones`（可用区详情），适合在编排 `ZoneMappings` 前做前置校验，或与调用方传入的候选 `ZoneId` 取交集。[ROS DATASOURCE::ALB::Zones](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
- `RefreshOptions` 控制栈更新时是否刷新查询结果，官方 schema 的 AllowedValues 为 `Always`（更新时刷新）与 `Never`（不刷新）。把该值开放为参数时按同一枚举约束调用方输入，不要凭记忆填写未收录的取值。
- 数据源不可用时，可调用 ALB `DescribeZones` API 查询支持 ALB 的可用区，再与计划可用区取交集；结论以目标地域实际返回为准。

## 创建实例的关键约束（ALIYUN::ALB::LoadBalancer）

必填 `VpcId`、`AddressType`、`LoadBalancerEdition`、`ZoneMappings`、`LoadBalancerBillingConfig`。以下为常用字段摘要，完整属性以 [ROS ALIYUN::ALB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer) 为准。

- `ZoneMappings` 每项填 `ZoneId` 与该可用区内属于实例 VPC 的 `VSwitchId`，每区一个交换机。公开 ROS 文档要求至少两个可用区；少数本地地域存在单可用区例外，部署前按上节查询结果核对目标地域，不要把“两区”当成所有地域的绝对约束。
- `AddressType` 取 `Intranet`（私网）或 `Internet`（公网），首字母大写，不能沿用 CLB 的小写 `internet/intranet`。私网实例不要附加公网 EIP（`ZoneMappings[].AllocationId`）或带宽包；公网场景再按需选择相关字段。
- `LoadBalancerEdition` 常见取值 `Basic`、`Standard`、`StandardWithWaf`，完整枚举见官方定义。需要 WAF 集成选 `StandardWithWaf`；版本还限制后端能力，如连接优雅中断仅标准版与 WAF 增强版支持（见后端专题）。
- 计费写嵌套的 `LoadBalancerBillingConfig.PayType`，按量付费为 `PostPay`；不要使用顶层 `PayType`。
- `AddressIpVersion` 规范写法 `IPv4`，双栈为 `DualStack`；部分版本也接受 `Ipv4` 别名，跨环境模板统一用 `IPv4` 更稳妥。`AddressAllocatedMode`（`Fixed`/`Dynamic`）的 IP 分配行为按目标版本核验。
- `DeletionProtectionEnabled` 为布尔属性，默认 `false`；生产实例建议开启删除保护。

## 复用已有实例与同栈创建

- 同栈创建：下游资源用 `Ref` 取实例 ID 建立依赖；对外域名用 `Fn::GetAtt` 取实例的 `DNSName`。`DNSName` 是实例属性而非监听属性，不能用常量字符串伪造。
- 复用已有实例：不声明 `LoadBalancer` 资源，监听等资源的实例 ID 由参数接收；`VpcId`、`ZoneId`、`VSwitchId`、证书 ID 等外部标识同样参数化，不写死真实云资源 ID。复用前确认实例版本、地址类型与后端能力满足本次设计。

## 易错边界

- 不要把 CLB（`ALIYUN::SLB`）的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 等字段套到 ALB 上。
- 本页是核对过的常用字段摘要，不是完整 schema。未覆盖属性、条件必填项或校验报错时，查目标版本官方资源定义或 ROS `GetResourceType`，不据摘录推断完整枚举。
