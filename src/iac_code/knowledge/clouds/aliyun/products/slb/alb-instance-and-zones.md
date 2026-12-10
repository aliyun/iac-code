# ALB 实例与可用区规划

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

应用型负载均衡 ALB 面向 HTTP、HTTPS 和 QUIC 等应用层负载场景，提供基于内容的路由，是阿里云官方提供的云原生 Ingress 网关（[什么是应用型负载均衡 ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)）。转发链路按“实例 → 服务器组 → 监听 → 转发规则”的依赖顺序搭建：同栈创建用 `Fn::GetAtt` 传递 ID，复用已有资源则经参数传入对应 ID。

## 先查询可用区再规划网络

`DATASOURCE::ALB::Zones` 查询当前地域支持 ALB 的可用区，只读取信息、不创建云资源，无必填属性：

- 输出 `ZoneIds` 为可用区 ID 列表，`Zones` 为详情列表（项含 `ZoneId`、`LocalName`），均用 `Fn::GetAtt` 获取；输出是列表，引用单个可用区时注意取值方式与索引边界。
- `RefreshOptions` 可选，取 `Always`（每次资源栈更新都重新查询）或 `Never`（栈更新时不刷新），默认值按资源定义核对。它只影响更新期的刷新行为，不是创建时的查询开关；长期运行的栈需要感知可用区变化就显式用 `Always`。
- `RefreshOptions` 可直接写枚举字面量，也可用 `Ref` 引用字符串参数由调用方传值；无论哪种写法，实际取值必须落在 `Always`/`Never` 内。
- 可用区支持已知、复用已有交换机时，直接经参数传入 `VSwitchId`，可不声明该数据源。

来源：[DATASOURCE::ALB::Zones schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。

## 实例关键配置

`ALIYUN::ALB::LoadBalancer`：

- `VpcId` 选择专有网络；每个 `ZoneMappings` 项用 `ZoneId` 与位于该可用区的 `VSwitchId`，至少指定两个可用区；可用区 ID 建议取自 `ZoneIds`，避免写死不支持的可用区。
- 实例版本用 `LoadBalancerEdition`（`Basic`、`Standard`、`StandardWithWaf`），需要 WAF 集成选 `StandardWithWaf`；地址用 `AddressType`（`Intranet` 或 `Internet`）和 `AddressIpVersion`（`IPv4` 或 `DualStack`）。
- 按量计费用 `LoadBalancerBillingConfig.PayType: PostPay`；删除保护用布尔属性 `DeletionProtectionEnabled`。
- 同栈下游资源用 `Fn::GetAtt` 取 `LoadBalancerId` 关联监听；对外接入域名用 `DNSName`，供解析或下游资源引用。

来源：[ALIYUN::ALB::LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)。

## 易错边界

- 可用区少于两个不满足实例创建约束；跨地域部署须重新查询可用区，不能复用其他地域的 `ZoneIds`。
- 数据源不校验交换机归属，查询结果也不会自动约束 `ZoneMappings`；交换机须属于实例 VPC 且位于所填可用区，不匹配的错误在实例创建阶段才暴露。
- ALB 的 `AddressIpVersion` 取值为 `IPv4`/`DualStack`，与 NLB 实例的 `Ipv4` 拼写不同，跨产品复制配置时须改写。
