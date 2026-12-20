# 阿里云私网连接 PrivateLink

PrivateLink 让阿里云 VPC（及已连通该 VPC 的本地数据中心）经私有网络访问其他 VPC 中的服务，避免公网暴露并简化网络架构，支持同地域与跨地域连接。官方按接入对象区分访问已集成阿里云服务与共享自建服务，见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。

## 接入选型

本页先按接入对象、责任方与生命周期选定 ROS 类型，并集中给出常见选型、挂载方式与生效条件；独立挂载的必填属性、不可更新边界、后端类型、可用区与返回清单在本表给出常用结论。需要核对依赖顺序、版本差异、类型准入争议、输入/输出错位或既有独立挂载迁移时，再打开对应专题；专题事实与目标版本冲突时以官方资源定义为准，未摘录枚举或条件不推断。

| 接入对象与责任方 | ROS 类型 | 用途、依赖与关键边界 | 按需专题 |
| --- | --- | --- | --- |
| 已集成私网连接的阿里云服务；阿里云是提供方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，在选定可用区交换机生成 ENI 并由安全组控流；`ServiceName` 取[官方集成清单](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)，不声明服务或挂载；集成范围未核实不得改走自建发布。 | [接入对象核对](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md) |
| 他方已发布的自建服务；本方是使用方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，用提供方 `ServiceId`/`ServiceName`（二选一），不重复发布或挂载；VPC、交换机、安全组须已存在，发布侧前提由提供方保证。 | [创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)、[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md) |
| 自建服务；本方是提供方 | `ALIYUN::PrivateLink::VpcEndpointService` | 创建服务发布入口，不创建后端；后端须已存在、支持 PrivateLink 且与服务同地域。`User` 白名单与 `AutoAcceptEnabled` 审批独立核对；`Payer` 创建前定值且不可更新；`ConnectBandwidth` 为默认连接带宽峰值、允许原地调整，勿与付费方变更边界混用。 | [核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)、[服务输入变更与排错](knowledge://clouds/aliyun/products/privatelink/service-input-change-and-troubleshooting.md) |
| 提供方独立挂载后端 | `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 向已有或新建终端节点服务独立挂载一个已存在后端，只管理挂载关系，不创建后端，也不替代服务白名单、审批、后端健康或端到端连通性验证；后端须支持 PrivateLink 且与服务同地域。`ServiceId` 指目标服务、`ResourceId` 指该后端，二者与 `ResourceType` 必填且创建后不可更新；`ZoneId` 可选且不可更新，须与后端实际可用区一致；换后端、可用区或目标服务按挂载替换规划，并把服务、后端与消费侧处置分开，未请求变更不纳入重建。已证实后端为 CLB（`slb`）、ALB（`alb`）、NLB（`nlb`）（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)），其他类型须另有官方挂载依据。返回仅 `ResourceId`、`ServiceId`、`ResourceType`；导出用 `Fn::GetAtt` 读返回属性，不用 `Ref` 资源或输入参数代替。 | 依赖顺序、类型准入、输入输出与排错重试：[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)；换后端、可用区或目标服务：[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md) |

**挂载方式**：后端创建时已确定且与服务同生命周期，用 `VpcEndpointService.Properties.Resource` 内联，不声明 `VpcEndpointServiceAttachment`；后端晚确定、增量添加或挂载关系独立管理，才用 `VpcEndpointServiceAttachment`。同一后端只选一种，不得既内联又独立挂载。

**复用与跨栈**：同栈用 ROS 引用；跨账号或跨栈由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入。已有后端、网络对象、账号 ID 与外部已发布服务用参数或引用表达，不重复创建；只读取已有服务信息时不声明创建类资源。

## 关键约束与操作判断

- **地域与可用区**：同地域需使用方可用区与后端可用区有交集；跨地域由提供方启用跨地域共享并核对后端类型与两侧地域支持。发布前提见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，就近解析不符预期见[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)。
- **每区 ENI 私网 IP 数量**：`ALIYUN::PrivateLink::VpcEndpoint` 的 `ZonePrivateIpAddressCount` 唯一取值 `1` 且创建后不可更新，不是多地址或扩缩容开关。见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)与[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- **终端节点写操作被拒**：STS 身份修改或删除既有 `ALIYUN::PrivateLink::VpcEndpoint` 被拒时，按调用方式、创建时 `ProtectedEnabled` 与创建者身份分流，先处理调用身份、不盲目重建；非 STS 调用不据此下结论。见[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)。
- **服务删除策略**：已发布 `ALIYUN::PrivateLink::VpcEndpointService` 仅调整 `DeletionForce` 时按原地更新规划；`true` 强制删除、`false` 不强制删除，该开关不保留后端、挂载、白名单或消费侧连接。见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- **独立挂载迁移**：既有独立挂载更换后端、可用区或目标服务时，逐项比对 `ServiceId`、`ResourceId`、`ResourceType`、`ZoneId`；任一差异按挂载替换规划，并把服务、后端与消费侧处置分开，未请求对象保持原状。删除与连接语义未证实处待核验。见[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)。
- **资源输入与返回**：终端节点、服务创建与独立挂载的输入和返回字段不可混用；导出新建服务 ID 只读 `ALIYUN::PrivateLink::VpcEndpointService` 的 `Fn::GetAtt` `ServiceId`。属性外部化为栈参数时，必填且无默认值用省略 `Default` 表达；`Required: true` 仅前端展示、不影响参数校验。字段层级与类型映射见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)与[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- **验证边界**：结构校验只确认类型、层级、引用与依赖，不验证账号权限、白名单与审批生效、后端健康、可用区库存、交换机 IP 余量或端到端连通性。

## 官方资料

- [私网连接](https://help.aliyun.com/zh/privatelink/)、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- ROS 资源：[VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)、[VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[VpcEndpointServiceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)。
