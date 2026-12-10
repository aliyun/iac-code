# 复用已有 NLB 与查询

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- `DATASOURCE::NLB::LoadBalancer` 用于查询已有 NLB 并把属性暴露给栈内下游资源，不创建、不修改实例；适合实例由其他栈管理、本栈只需引用其 VPC、域名或状态等属性。
- 由本栈负责创建和管理实例时改用 `ALIYUN::NLB::LoadBalancer`，见 [规划 NLB 实例与网络](knowledge://clouds/aliyun/products/slb/nlb-instance-planning.md)。

## 查询条件与输出

- 查询条件 `LoadBalancerId` 为可选字符串；复用已有实例时优先由调用方传入精确 ID，避免用名称等宽泛条件再自行筛选。地域、账号与实例 ID 应来自调用方输入或上游输出。
- 常用输出包括 `LoadBalancerId`、`VpcId`、`DNSName`、`LoadBalancerName`、`LoadBalancerStatus`、`LoadBalancerBusinessStatus`、`AddressType`、`AddressIpVersion`、`ZoneMappings`、`RegionId`、`ResourceGroupId` 与 `Tags`；完整输出列表以官方数据源定义为准。
- 下游引用用 `Fn::GetAtt` 读取输出属性，例如 `VpcId` 用于网络归属判断、`DNSName` 用于访问入口；引用写法以 [ROS 模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md) 为准。
- 复用实例继续配置监听时，把查询到的 `LoadBalancerId` 传给 `ALIYUN::NLB::Listener`，见 [配置 NLB 监听、TLS 与客户端地址](knowledge://clouds/aliyun/products/slb/nlb-listener-tls-and-client-ip.md)。

## 刷新与未命中处理

- `RefreshOptions` 为可选字符串，控制栈更新时数据源是否刷新；摘录中的常见示例为 `Always` 与 `Never`，完整语义以官方数据源定义为准。实例属性可能在栈外被修改，更新时按是否重新读取当前值选择刷新策略；刷新策略不等于运行时巡检。
- 查询结果不符合预期时，先核对输入的 `LoadBalancerId`、地域与账号，再看 `LoadBalancerStatus` 与 `LoadBalancerBusinessStatus` 等输出，确认实例处于预期状态后才关联下游资源。
- 数据源未返回某字段时，先查目标版本的官方输出定义；不要凭记忆、ALB/CLB 字段或 API 参数推断，也不要为刷新属性而重建 NLB。
- 官方元数据或文档暂时不可用时只能视为未核实，不能据此判定该数据源或字段不支持；以可核对的官方定义为准。

## 易错边界

- 数据源是只读能力，不要用它替代创建型资源，也不要为了获取属性而重建既有实例。
- 查询条件、地域与账号不匹配是常见未命中原因；先核对输入和状态，再检查 schema 或输出定义。
- 查询成功不代表实例健康、权限、库存或后端可用；运行状态以云侧实际查询为准。

官方参考：[ROS DATASOURCE::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)
