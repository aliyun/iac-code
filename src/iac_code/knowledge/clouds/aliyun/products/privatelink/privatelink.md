# 阿里云私网连接 PrivateLink

PrivateLink 用于在阿里云 VPC 与部署在其他 VPC 中的服务之间建立安全稳定的私有连接；已接入该 VPC 的本地数据中心也可通过私网访问这些服务。服务提供方把支持 PrivateLink 的后端资源发布为终端节点服务，服务使用方在自己的 VPC 内创建终端节点，PrivateLink 在所选交换机上生成托管弹性网卡（ENI）承接流量，客户端使用终端节点域名访问服务。该模式避免公网传输风险并简化网络架构；账号权限、地域与可用区支持、库存、IP 余量、后端能力与实际连通性仍需部署方按环境核对。产品定位见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)。

## 资源选型与接入链路

| ROS 类型 | 角色 | 何时选择 |
| --- | --- | --- |
| `ALIYUN::PrivateLink::VpcEndpointService` | 服务提供方 | 创建终端节点服务，发布后端资源，并集中管理账号白名单、连接审批、默认连接带宽与计费方。后端与服务生命周期一致时可内联声明 `Resource`。详见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。 |
| `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 服务提供方 | 向已有或新建的终端节点服务增量挂载一个后端资源，适合后端晚于服务确定、服务与后端分步管理，或挂载关系需要单独生命周期的场景。详见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。 |
| `ALIYUN::PrivateLink::VpcEndpoint` | 服务使用方 | 在使用方自己的 VPC 内创建终端节点，关联终端节点服务并在指定可用区与交换机生成 ENI，由使用方安全组控制到 ENI 的流量。详见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)；已有终端节点迁移可用区或私网 IP 时见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。 |

接入链路是“后端服务资源 → 终端节点服务 → 可选服务资源挂载 → 终端节点 → 使用方 VPC 内的 ENI 与客户端”。同栈创建时，后端、服务、挂载和终端节点可以用 ROS 引用关系连接；跨账号或跨栈时，提供方输出 `ServiceId` 或 `ServiceName`，使用方将其作为参数传入。

## 核心操作判断

- **复用与新建**：已有后端负载均衡、VPC、交换机、安全组、账号 ID 或外部已发布服务用参数表达，不在本栈重复创建；本栈新建的是终端节点服务、挂载关系或终端节点。同栈新建的后端可用资源引用连接，但仍需确认其支持 PrivateLink。
- **发布方式**：创建服务时后端已确定，优先在 `VpcEndpointService.Properties.Resource` 内联声明；需要增量挂载、后端独立演进或挂载关系单独管理时，使用 `VpcEndpointServiceAttachment`。同一后端资源只选择一种挂载方式。
- **服务关联**：终端节点在 `ServiceId` 与 `ServiceName` 中二选一。同栈服务用 `Fn::GetAtt` 获取提供方资源输出；跨栈或已有服务用参数传入并引用，不要同时填写或臆造服务标识。
- **可用区与地域**：同地域接入时，至少一个使用方 `Properties.Zone[].ZoneId` 与服务后端所在可用区相同，对应 `VSwitchId` 必须属于该可用区且位于终端节点 `VpcId` 所指 VPC。跨地域接入须由提供方启用跨地域共享，并确认后端类型与两侧地域支持，见[同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- **终端节点配置迁移**：官方属性表把 `Zone` 列表标为允许更新，仅覆盖新增或移除可用区成员；列表项内 `ZoneId`、`VSwitchId`、`Ip` 与 `VpcId`、`ServiceId`/`ServiceName` 均不可更新。把已接入可用区改到另一台交换机或改用指定私网 IP 属于改写既有条目，不能承诺原地更新，应按不可更新约束规划迁移并复核连接与访问地址，未请求变更的配置保持原样；判断依据、处理方式与复核清单见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- **就近解析**：多可用区接入期望同可用区优先时，由服务侧 `ZoneAffinityEnabled` 控制（Boolean，默认 `false` 即不支持，创建后允许更新、可原地开启），与可用区交集要求是两个独立条件。解析或转发路径不符预期时，先确认交集、白名单与连接审批等前提，再核对开关；开启条件与排查顺序见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。
- **责任边界**：账号白名单、连接审批、服务资源与计费方由提供方管理；终端节点所属 VPC、交换机、安全组和客户端访问域名由使用方管理。跨账号接入前，提供方白名单需包含使用方账号。
- **验证边界**：模板或结构校验只能确认类型、嵌套路径、引用与依赖关系；不验证账号权限、白名单生效、审批状态、地域与可用区库存、交换机 IP 余量、后端能力或端到端连通性。

## 官方来源

- [私网连接](https://help.aliyun.com/zh/privatelink/)、[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- [ALIYUN::PrivateLink::VpcEndpointService](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[ALIYUN::PrivateLink::VpcEndpointServiceAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)、[ALIYUN::PrivateLink::VpcEndpoint](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)。
