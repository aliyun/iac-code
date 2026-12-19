# 阿里云私网连接 PrivateLink

PrivateLink 让阿里云 VPC（及已连通该 VPC 的本地数据中心）经私有网络访问其他 VPC 中的服务，避免公网暴露并简化网络架构，支持同地域与跨地域连接。官方按接入对象区分访问已集成阿里云服务与共享自建服务两类场景，见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。

## 接入选型

先判定接入对象、责任方与是否发布，再决定声明哪些资源；后端确定时机与生命周期决定挂载方式。一次选型只读表中对应专题：新建/配置服务且内联后端只需入口与[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，其余专题仅在问题涉及时再读。

| 接入对象与责任方 | ROS 类型 | 用途、依赖与关键边界 | 按需专题 |
| --- | --- | --- | --- |
| 已集成私网连接的阿里云服务；阿里云是提供方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，在指定可用区交换机生成 ENI，由安全组控流；`ServiceName` 取[官方集成清单](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)，不声明服务或挂载；集成范围未核实不得改走自建发布。 | [接入对象核对](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md) |
| 他方已发布的自建服务；本方是使用方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，用提供方 `ServiceId`/`ServiceName`（二选一），不重复发布或挂载。VPC、交换机、安全组须已存在；服务已发布、后端已挂载、账号在白名单、连接已接受由提供方保证。 | [创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)、[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md) |
| 自建服务；本方是提供方 | `ALIYUN::PrivateLink::VpcEndpointService` | 创建服务发布入口，不创建后端；后端须已存在且支持 PrivateLink。`User` 白名单与连接审批是独立前提，分别核对；`AutoAcceptEnabled` 默认 `false`（需审批）；付费方在创建前由提供方与使用方约定，`Payer` 仅 `Endpoint`（使用方付费）或 `EndpointService`（提供方付费），官方未给默认值且创建后不可更新，变更须按不可更新边界提前规划。 | [核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)、[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)、[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md) |
| 提供方分步挂载后端 | `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 向已有或新建服务挂载一个已存在后端，只管理挂载关系，不创建后端；`ServiceId` 指向目标服务。 | 仅独立挂载时读取：[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md) |

**挂载方式**：后端创建时已确定且与服务同生命周期，用 `VpcEndpointService.Properties.Resource` 内联，不声明 `VpcEndpointServiceAttachment`、不必读挂载专题；后端晚确定、增量添加或挂载关系独立管理，才用 `VpcEndpointServiceAttachment`。同一后端只选一种。

**复用与跨栈**：同栈用 ROS 引用；跨账号或跨栈由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入。已有后端、网络对象、账号 ID 与外部已发布服务用参数或引用表达，不重复创建；只读取已有服务信息时不声明创建类资源。

其他专题：[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)（后端类型、地域、计费与发布运维）、[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)（删除策略与既有配置保护）、[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)（可用区/交换机/私网 IP 变更）、[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)（解析不就近）、[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)（STS 托管保护）。

## 关键约束与操作判断

- **地域与可用区**：同地域接入需使用方可用区与后端可用区有交集；跨地域由提供方启用跨地域共享并核对后端类型与两侧地域支持，见[发布前提](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- **每区 ENI 私网 IP 数量**：`ALIYUN::PrivateLink::VpcEndpoint` 的 `ZonePrivateIpAddressCount` 官方唯一取值为 `1`，创建后不允许更新；不能作为单可用区多地址或原地扩缩容的开关。数量与指定地址边界见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)与[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- **终端节点写操作被拒**：用 STS 身份修改或删除既有 `ALIYUN::PrivateLink::VpcEndpoint` 被拒时，先按实际调用方式、创建时的 `ProtectedEnabled`（默认 `false`、创建后不可更新）与调用者是否为创建终端节点的用户分流；非 STS 调用不据此开关下结论。命中托管保护时不把权限拒绝归因于网络连通性、不把该开关当原地修复项，也不盲目重建，见[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)。
- **服务删除策略迁移**：已发布 `ALIYUN::PrivateLink::VpcEndpointService` 仅调整 `DeletionForce` 时按原地更新规划，不为该开关重建服务；官方标注该属性允许更新，`true` 强制删除、`false` 不强制删除。该开关只表达删除行为，不是保留既有后端、挂载、白名单或消费侧连接的保护；未请求变更的白名单、审批、带宽与挂载配置保持原值，默认值与删除连带范围先核对官方删除语义，见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- **资源输入与返回**：终端节点（消费侧）、服务创建与独立挂载的输入和返回字段不可混用；导出新建服务 ID 读 `ALIYUN::PrivateLink::VpcEndpointService` 的 `Fn::GetAtt` `ServiceId`，不用输入参数或终端节点返回替代。字段层级、必填性与返回清单见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)；终端节点的字段、层级、类型与输入映射见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- **验证边界**：结构校验只确认类型、层级、引用与依赖，不验证账号权限、白名单与审批生效、后端健康、可用区库存、交换机 IP 余量或端到端连通性。

## 官方资料

- [私网连接](https://help.aliyun.com/zh/privatelink/)、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)、[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。
- ROS 资源：[VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[VpcEndpointServiceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
