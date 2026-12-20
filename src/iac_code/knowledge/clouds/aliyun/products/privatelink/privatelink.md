# 阿里云私网连接 PrivateLink

PrivateLink 让阿里云 VPC（及已连通该 VPC 的本地数据中心）经私有网络访问其他 VPC 中的服务，避免公网暴露并简化网络架构，支持同地域与跨地域连接。官方按接入对象区分访问已集成阿里云服务与共享自建服务，见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。

## 接入选型

查阅顺序：

1. 先在下表按接入对象、责任方与是否发布选定唯一 ROS 类型；本表是资源索引。
2. 创建或配置 `ALIYUN::PrivateLink::VpcEndpointService` 需要字段事实时，读取[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)；独立挂载的后端类型准入、字段与参数映射读取[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)；既有服务变更或输入/返回排错读取[服务输入变更与排错](knowledge://clouds/aliyun/products/privatelink/service-input-change-and-troubleshooting.md)；其他专题按问题类型选用。
3. 提供方发布前置按决策先后定位：后端与挂载方式→白名单与审批→创建前定付费方→带宽等可更新运行参数，字段事实见核对专题。
4. 核对专题的字段事实已对照官方属性表；专题未覆盖、版本差异或冲突时，再回查官方资料。

| 接入对象与责任方 | ROS 类型 | 用途、依赖与关键边界 | 按需专题 |
| --- | --- | --- | --- |
| 已集成私网连接的阿里云服务；阿里云是提供方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，在指定可用区交换机生成 ENI，由安全组控流；`ServiceName` 取[官方集成清单](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)，不声明服务或挂载；集成范围未核实不得改走自建发布。 | [接入对象核对](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md) |
| 他方已发布的自建服务；本方是使用方 | `ALIYUN::PrivateLink::VpcEndpoint` | 只创建终端节点，用提供方 `ServiceId`/`ServiceName`（二选一），不重复发布或挂载。VPC、交换机、安全组须已存在；服务发布、后端挂载、白名单与连接接受由提供方保证。 | [创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)、[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md) |
| 自建服务；本方是提供方 | `ALIYUN::PrivateLink::VpcEndpointService` | 创建服务发布入口，不创建后端；后端须已存在且支持 PrivateLink。`User` 白名单与 `AutoAcceptEnabled` 审批独立核对，后者默认 `false`；`Payer` 创建前定值且不可更新；`ConnectBandwidth` 是默认连接带宽峰值、允许原地调整，区间与单位见核对专题，勿与付费方变更边界混用。 | [核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)、[服务输入变更与排错](knowledge://clouds/aliyun/products/privatelink/service-input-change-and-troubleshooting.md) |
| 提供方分步挂载后端 | `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 向已有或新建服务独立挂载一个已存在后端，只管理挂载关系，不创建后端；`ServiceId` 指向目标服务。后端类型准入以目标官方 ROS 定义 `ResourceType` 为准，已核对列出 `slb`/`alb`/`nlb`；`gwlb` 未经枚举或等效官方挂载说明证实不写入，缺证据时停手或改选已证实后端，不由消费侧能力、CDK 字段或 `ZoneId` 条件推出。 | 仅独立挂载时读取：[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md) |

**挂载方式**：后端创建时已确定且与服务同生命周期，用 `VpcEndpointService.Properties.Resource` 内联，不声明 `VpcEndpointServiceAttachment`、不必读挂载专题；后端晚确定、增量添加或挂载关系独立管理，才用 `VpcEndpointServiceAttachment`。同一后端只选一种。

**复用与跨栈**：同栈用 ROS 引用；跨账号或跨栈由提供方输出 `ServiceId`/`ServiceName`，使用方作为参数传入。已有后端、网络对象、账号 ID 与外部已发布服务用参数或引用表达，不重复创建；只读取已有服务信息时不声明创建类资源。

其他专题：[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)、[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)、[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)、[排查可用区就近解析](knowledge://clouds/aliyun/products/privatelink/diagnose-zone-affinity.md)、[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)。

## 关键约束与操作判断

- **地域与可用区**：同地域接入需使用方可用区与后端可用区有交集；跨地域由提供方启用跨地域共享并核对后端类型与两侧地域支持，见[发布前提](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)与[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- **每区 ENI 私网 IP 数量**：`ALIYUN::PrivateLink::VpcEndpoint` 的 `ZonePrivateIpAddressCount` 官方唯一取值为 `1`，创建后不允许更新；不能作为单可用区多地址或原地扩缩容开关。边界见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)与[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- **终端节点写操作被拒**：STS 身份修改或删除既有 `ALIYUN::PrivateLink::VpcEndpoint` 被拒时，先按调用方式、创建时 `ProtectedEnabled`（默认 `false`、创建后不可更新）与调用者是否为创建者分流；非 STS 调用不据此开关下结论。命中托管保护时不归因于网络连通、不当原地修复、不盲目重建，见[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)。
- **服务删除策略迁移**：已发布 `ALIYUN::PrivateLink::VpcEndpointService` 仅调整 `DeletionForce` 时按原地更新规划；`true` 强制删除、`false` 不强制删除。该开关只表达删除行为，不保留后端、挂载、白名单或消费侧连接；未请求配置保持原值，默认值与删除连带范围先核对官方语义，见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- **资源输入与返回**：终端节点、服务创建与独立挂载的输入和返回字段不可混用；导出新建服务 ID 只读 `ALIYUN::PrivateLink::VpcEndpointService` 的 `Fn::GetAtt` `ServiceId`。字段层级、必填性、返回清单与输入映射见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)与[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- **验证边界**：结构校验只确认类型、层级、引用与依赖，不验证账号权限、白名单与审批生效、后端健康、可用区库存、交换机 IP 余量或端到端连通性。

## 官方资料

- [私网连接](https://help.aliyun.com/zh/privatelink/)、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)、[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。
- ROS 资源：[VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[VpcEndpointServiceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
