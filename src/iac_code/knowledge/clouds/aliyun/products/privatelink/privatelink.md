# 阿里云私网连接 PrivateLink

PrivateLink 用于让阿里云 VPC 或本地数据中心经私有网络安全访问部署在其他 VPC 中的服务，避免公网暴露，也无需为两侧打通整网路由。服务提供方把支持 PrivateLink 的负载均衡发布为终端节点服务；服务使用方在自己的 VPC 内创建接口终端节点，PrivateLink 在选定可用区的交换机中生成弹性网卡（ENI）承接流量。两侧可属于不同阿里云账号：白名单与连接审批由提供方管理，使用方安全组只管控自己 VPC 到终端节点 ENI 的流量。依据[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)与[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。

本页适用于本组 ROS 资源的选型与配置判断：`ALIYUN::PrivateLink::VpcEndpointService`、`ALIYUN::PrivateLink::VpcEndpointServiceAttachment`、`ALIYUN::PrivateLink::VpcEndpoint`。反向终端节点、网关型负载均衡等其他产品能力不在本组资源覆盖范围内，使用前查[产品文档](https://help.aliyun.com/zh/privatelink/)与目标资源 schema。地域和可用区支持、库存、账号权限、交换机 IP 余量、已有实例是否满足 PrivateLink 条件与实际连通性需部署方核对，不能仅凭模板结构推断。

## 什么时候选择

- 服务提供方要把已有负载均衡发布给同账号或跨账号 VPC 私网访问，且不暴露公网入口。
- 服务使用方只想在自己 VPC 内创建私网访问入口，不打通对端网络、不管理对端路由。
- 要保留两层控制：提供方用白名单与审批决定谁能连接，使用方用安全组决定本 VPC 哪些流量可到终端节点 ENI。

## ROS 资源选择

依赖链路：已有服务资源（负载均衡）→ `ALIYUN::PrivateLink::VpcEndpointService` → 可选 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` → `ALIYUN::PrivateLink::VpcEndpoint` → 使用方 VPC 内客户端。

| ROS 类型 | 角色 | 选择条件 |
| --- | --- | --- |
| `ALIYUN::PrivateLink::VpcEndpointService` | 服务提供方 | 创建终端节点服务，集中声明后端、账号白名单、连接审批、默认连接带宽与付费方。详见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。 |
| `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 服务提供方 | 向已有服务增量挂载单个后端；后端晚于服务确定或挂载关系需独立管理时选择。详见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。 |
| `ALIYUN::PrivateLink::VpcEndpoint` | 服务使用方 | 在自身 VPC 创建终端节点并在指定交换机生成 ENI；已知 `ServiceId` 或 `ServiceName` 且消费侧网络、安全组就绪时选择。详见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。 |

核心判断：

- **复用已有还是同栈新建**：已有负载均衡、VPC、交换机、安全组、账号 ID 与外部已发布服务用参数传入，不为已有对象重复创建资源；本栈新建的服务、挂载关系与终端节点用资源声明并以引用连接。
- **内联还是独立挂载**：创建服务时后端已确定，用 `VpcEndpointService.Resource` 内联列表；向已有服务增量挂载或单独管理挂载关系，用 `VpcEndpointServiceAttachment`。同一后端只在其中一处声明，避免重复挂载与配置漂移。
- **后端类型**：产品指南支持公网/私网 NLB、公网/私网 ALB 与按量付费私网 CLB。ROS schema 摘录中 `ServiceResourceType` 常见示例为 `slb`、`alb`（摘录截断），Attachment 的 `ResourceType` 为 `slb`/`alb`/`nlb`；内联 `Resource[].ResourceType` 的取值未在摘录中完整列出。不要跨层级或跨资源回填枚举，各字段可用取值以对应官方 schema 为准。
- **同栈还是跨栈**：同栈消费侧用 `Fn::GetAtt` 引用服务的 `ServiceId` 或 `ServiceName`；跨栈、跨账号或接入外部服务时由对端把服务 ID 或名称作为参数传入，不在消费栈重复声明提供方资源。
- **责任边界**：跨账号接入需同时满足提供方白名单授权与连接被接受；仅创建终端节点不代表连接可用。可用区须在终端节点服务提供服务的可用区内选择，并与所选交换机可用区一致；高可用建议两侧都使用多可用区。详见[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。

完整字段定义分别见[VpcEndpointService schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[VpcEndpointServiceAttachment schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)与[VpcEndpoint schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。

ROS 模板结构校验只能核对类型、引用和字段形状，不能验证白名单生效、审批完成、库存、IP 余量、可用区实际可用或端到端连通性。
