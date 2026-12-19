# 发布终端节点服务（ALIYUN::PrivateLink::VpcEndpointService）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

终端节点服务是服务提供方发布私网服务的入口：声明后端服务资源、账号白名单、连接审批、默认连接带宽峰值与付费方，服务使用方凭白名单内的账号创建终端节点发起连接。本资源只创建服务发布关系，不创建后端负载均衡实例。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。

## 何时采用与前提索引

提供方把支持 PrivateLink 的后端发布给其他 VPC 或账号使用，并集中控制授权、审批、带宽与付费方时采用本资源；仅消费外部服务时不声明。选型、前提与挂载方式按主入口结论判断，分支核对见[接入对象选型](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md)，增量挂载字段见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。本页只补后端类型、地域、计费与发布运维判断。

## 后端类型、地域与顺序

- **后端位置与输入**：后端实例须位于终端节点服务所在地域；已有实例 ID 与所在可用区用参数传入，不要写死业务实例 ID，也不要在本栈重复创建后端。
- **后端类型与地域限制**：同地域共享支持公网和私网类型的 NLB、公网和私网类型的 ALB，以及按量付费的私网 CLB；跨地域共享由提供方启用远程访问地域，且服务资源须至少部署在两个可用区。见[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。产品场景支持的类型不等于目标 schema 的完整取值白名单，字段层级与常见示例见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- **白名单与审批**：两类独立前提的判断见主入口选型表；`User` 字段写法、`AutoAcceptEnabled` 默认值与取值语义见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- **先后顺序**：先创建服务并完成后端挂载，再让终端节点接入；同栈“先挂载、后连接”的显式 `DependsOn` 判断见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- **服务标识传递**：`ServiceId`/`ServiceName` 的生成时机、引用与跨栈传递见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。

## 发布与运维决策

属性层级、类型、必填性、取值范围与 `Fn::GetAtt` 返回清单统一见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，此处只留影响发布与运维决策的项：

- **付费方**：创建前由提供方与使用方确认并写入 `Payer`；该字段不可更新，取值含义、默认值证据边界与变更规划统一见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，迁移分流见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- **带宽**：`ConnectBandwidth` 为默认连接带宽峰值，创建前与使用方在官方区间内定值；允许更新，后续按明确请求原地调整、不重建服务，与不可更新的付费方分开判断。区间、单位与更新边界见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- `ServiceResourceType` 业务明确要求服务级类型时才设置，创建前确认（创建后不可更新）；字段层级与常见示例见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- `ZoneAffinityEnabled` 控制可用区就近解析，允许原地更新；解析不符预期时按[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)的顺序处理，不必替换服务或重挂后端。
- `DeletionForce` 允许更新，只控制删除服务时的行为，不是保留既有后端、挂载或消费侧连接的保护项；已发布服务仅调整该开关的迁移判断见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)，属性取值与层级见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。`ResourceGroupId` 与 `Tags` 按治理需要设置，均不必默认补齐。

## 容易踩什么坑

- 默认补加服务顶层可选属性，或按“可选”反推必须逐项补齐；必填性分层见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- 服务创建或挂载成功只说明发布关系成立，不代表白名单、审批、后端健康、可用区匹配或端到端连通性已经可用。
- 模板迁移时把付费方当作可随时调整的运行参数；创建前决策与不可更新边界见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：`ConnectBandwidth` 为默认连接带宽峰值、Integer、可选、允许更新，取值 100~1024 Mbps。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)：支持的服务资源类型与计费方式、跨地域共享的可用区数量要求。
- [ROS 资源（Resources）语法](https://help.aliyun.com/zh/ros/user-guide/resources)：`DependsOn` 与 `Type`、`Properties` 平级，用于显式声明资源先后。
- [VpcEndpointServiceProps（ROS CDK）](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceProps/)。
