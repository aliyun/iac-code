# 阿里云私网连接 PrivateLink

PrivateLink 让阿里云 VPC（及已连通该 VPC 的本地数据中心）经私有网络访问其他 VPC 中的服务，避免公网暴露并简化网络架构，支持同地域与跨地域连接。官方按接入对象区分访问已集成阿里云服务与共享自建服务两类场景，见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。

## 接入选型

先判定接入对象、责任方与是否发布，再决定声明哪些资源；后端确定时机与生命周期决定挂载方式。一次选型只读表中对应专题：新建/配置服务且内联后端只需入口与[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，其余专题仅在问题涉及时再读。

| 接入对象与责任方 | ROS 类型 | 用途、依赖与关键边界 | 按需专题 |
| --- | --- | --- | --- |
| 已集成私网连接的阿里云服务；阿里云是提供方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，在指定可用区交换机生成 ENI，由安全组控流；`ServiceName` 取[官方集成清单](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)，不声明服务或挂载；集成范围未核实不得改走自建发布。 | [接入对象核对](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md) |
| 他方已发布的自建服务；本方是使用方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，用提供方 `ServiceId`/`ServiceName`（二选一），不重复发布或挂载。VPC、交换机、安全组须已存在；服务已发布、后端已挂载、账号在白名单、连接已接受由提供方保证。 | [创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md) |
| 自建服务；本方是提供方 | `ALIYUN::PrivateLink::VpcEndpointService` | 创建服务发布入口，不创建后端；后端须已存在且支持 PrivateLink。`User` 白名单与连接审批是独立前提，分别核对；`AutoAcceptEnabled` 默认 `false`（需审批）。 | [核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md) |
| 提供方分步挂载后端 | `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 向已有或新建服务挂载一个已存在后端，只管理挂载关系，不创建后端；`ServiceId` 指向目标服务。 | 仅独立挂载时读取：[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md) |

**挂载方式**：后端创建时已确定且与服务同生命周期，用 `VpcEndpointService.Properties.Resource` 内联，不声明 `VpcEndpointServiceAttachment`、不必读挂载专题；后端晚确定、增量添加或挂载关系独立管理，才用 `VpcEndpointServiceAttachment`。同一后端只选一种。

**复用与跨栈**：同栈用 ROS 引用；跨账号或跨栈由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入。已有后端、网络对象、账号 ID 与外部已发布服务用参数或引用表达，不重复创建；只读取已有服务信息时不声明创建类资源。

其他专题：[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)（后端类型、地域、计费与发布运维）、[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)（可用区/交换机/私网 IP 变更）、[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)（解析不就近）。

## 关键约束与操作判断

- **地域与可用区**：同地域接入需使用方可用区与后端可用区有交集；跨地域由提供方启用跨地域共享并核对后端类型与两侧地域支持，见[发布前提](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- **名称与引用**：调用方“某名称对应某资源类型”的左侧名称是资源逻辑 ID，右侧类型短名只填 `Type`，不是默认逻辑 ID；资源键、参数前缀（按逻辑 ID 拼接时）、`Ref`/`Fn::GetAtt` 第一元素和跨资源引用都跟随该名称，形似导出/输出动作的名称也是资源名。服务创建、独立挂载与消费侧字段不可混用。导出新建服务 ID 读服务 `Fn::GetAtt` 的 `ServiceId`，不用输入参数或终端节点返回。字段类型、必填分层与返回清单见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- **查证纪律**：常规创建与参数映射只读入口与[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)即可离线作答，不必再读其他专题、检索全库或抓取官方页面。参数命名、必填性、类型映射与参数元数据是通用约定，其他产品页面的同类写法不构成本资源额外约束，不必为寻找类比或确认措辞跨产品检索，也不先读通用模板页；仅未覆盖或冲突时查官方 schema 或[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。DNS 解析或 API 元数据临时不可用属临时故障，同一调用最多重试一次，仍失败按已核实知识继续并保留未核实项，不据此判定字段/API/取值不支持，也不改写已核实事实。
- **验证边界**：结构校验只确认类型、层级、引用与依赖，不验证账号权限、白名单与审批生效、后端健康、可用区库存、交换机 IP 余量或端到端连通性。

## 官方资料

- [私网连接](https://help.aliyun.com/zh/privatelink/)、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)、[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。
- ROS 资源：[VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[VpcEndpointServiceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
