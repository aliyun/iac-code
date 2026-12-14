# 阿里云私网连接 PrivateLink

PrivateLink 用于在阿里云 VPC 与部署在其他 VPC 中的服务之间建立安全稳定的私有连接；已接入该 VPC 的本地数据中心也可通过私网访问这些服务。服务提供方把支持 PrivateLink 的后端资源发布为终端节点服务，服务使用方在自己的 VPC 内创建终端节点，PrivateLink 在所选交换机上生成托管弹性网卡（ENI）承接流量，客户端使用终端节点域名访问服务。该模式避免公网传输风险并简化网络架构；账号权限、地域与可用区支持、库存、IP 余量、后端能力与实际连通性仍需部署方按环境核对。产品定位见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。

## 资源选型与接入链路

| ROS 类型 | 角色 | 何时选择 |
| --- | --- | --- |
| `ALIYUN::PrivateLink::VpcEndpointService` | 服务提供方 | 创建终端节点服务，发布后端资源，并集中管理账号白名单、连接审批、默认连接带宽与计费方。后端与服务生命周期一致时可内联声明 `Resource`。详见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。 |
| `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 服务提供方 | 向已有或新建的终端节点服务增量挂载一个后端资源，适合后端晚于服务确定、服务与后端分步管理，或挂载关系需要单独生命周期的场景。详见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。 |
| `ALIYUN::PrivateLink::VpcEndpoint` | 服务使用方 | 在使用方自己的 VPC 内创建终端节点，关联终端节点服务并在指定可用区与交换机生成 ENI，由使用方安全组控制到 ENI 的流量。详见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。 |

接入链路是“后端服务资源 → 终端节点服务 → 可选服务资源挂载 → 终端节点 → 使用方 VPC 内的 ENI 与客户端”。同栈创建时，后端、服务、挂载和终端节点可以用 ROS 引用关系连接；跨账号或跨栈时，提供方输出 `ServiceId` 或 `ServiceName`，使用方将其作为参数传入。

## 核心操作判断

- **复用与新建**：已有后端负载均衡、VPC、交换机、安全组、账号 ID 或外部已发布服务用参数表达，不在本栈重复创建；本栈新建的是终端节点服务、挂载关系或终端节点。同栈新建的后端可用资源引用连接，但仍需确认其支持 PrivateLink。
- **发布方式**：创建服务时后端已确定，优先在 `VpcEndpointService.Properties.Resource` 内联声明；需要增量挂载、后端独立演进或挂载关系单独管理时，使用 `VpcEndpointServiceAttachment`。同一后端资源只选择一种挂载方式。
- **服务关联**：终端节点在 `ServiceId` 与 `ServiceName` 中二选一。同栈服务用 `Fn::GetAtt` 获取提供方资源输出；跨栈或已有服务用参数传入并引用，不要同时填写或臆造服务标识。
- **可用区与地域**：同地域接入时，至少一个使用方 `Properties.Zone[].ZoneId` 与服务后端所在可用区相同，对应 `VSwitchId` 必须属于该可用区且位于终端节点 `VpcId` 所指 VPC。跨地域接入须由提供方启用跨地域共享，并确认后端类型与两侧地域支持，见[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- **就近解析**：多可用区接入期望同可用区优先时，由服务侧 `ZoneAffinityEnabled` 控制（Boolean，默认 `false` 即不支持就近解析，创建后允许更新、可原地开启），与可用区交集要求是两个独立条件。解析或转发路径不符预期时，先确认交集、白名单与连接审批等前提，再核对并原地开启该开关，不要直接替换服务或重挂后端；开启条件与排查顺序见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。
- **责任边界**：账号白名单、连接审批、服务资源与计费方由提供方管理；终端节点所属 VPC、交换机、安全组和客户端访问域名由使用方管理。跨账号接入前，提供方白名单需包含使用方账号。
- **验证边界**：模板或结构校验只能确认类型、嵌套路径、引用与依赖关系；不验证账号权限、白名单生效、审批状态、地域与可用区库存、交换机 IP 余量、后端能力或端到端连通性。

## 查询顺序与核对

- 本页与专题给出的资源约束、层级和排查结论已对照官方文档核实；已覆盖的问题直接采用本文结论，不必再在线抓取官方页面逐项复核，官方链接用于溯源与深入核对。
- 本文把摘录或样例中的部分取值称为“常见示例”，不将其写成完整枚举或校验白名单；本库未覆盖的字段、完整枚举或版本差异，查目标官方 ROS 资源 schema 或产品文档。
- 抓取官方页面或查询 API 元数据失败（如域名解析失败、元数据暂不可用）时，不要对同一目标反复重试：已覆盖的问题以本库结论为准，也不要因资料不可达而推断属性必填或补加未要求的字段；未覆盖的问题标注待核实并给出官方查询入口，不在正文推断缺失细节。

## 官方来源

- [私网连接](https://help.aliyun.com/zh/privatelink/)、[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- [ALIYUN::PrivateLink::VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[ALIYUN::PrivateLink::VpcEndpointServiceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
