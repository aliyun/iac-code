# 阿里云私网连接 PrivateLink

PrivateLink 让 VPC 或本地数据中心通过私网访问其他 VPC 的服务，无需开放公网或打通两侧路由。提供方用白名单与审批控制连接，使用方用安全组控制本 VPC 到终端节点网卡（ENI）的流量。见[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)与[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。

反向终端节点、网关型负载均衡等场景另查[产品文档](https://help.aliyun.com/zh/privatelink/)与目标资源定义。

## 接入方式

- **接入对象**：接入阿里云服务时按官方公布的服务名称创建终端节点，无需自己发布服务；接入提供方自建的终端节点服务时才走「发布 → 挂载 → 接入」链路。两类场景见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。

## ROS 资源选择

依赖链路：已有服务资源（负载均衡）→ `ALIYUN::PrivateLink::VpcEndpointService` → 可选 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` → `ALIYUN::PrivateLink::VpcEndpoint` → 使用方 VPC 内客户端。

| ROS 类型 | 角色 | 选择条件 |
| --- | --- | --- |
| `ALIYUN::PrivateLink::VpcEndpointService` | 服务提供方 | 创建终端节点服务，集中声明后端、账号白名单、连接审批、默认连接带宽与付费方。详见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。 |
| `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` | 服务提供方 | 向已有服务增量挂载单个后端；后端晚于服务确定或挂载关系需独立管理时选择。详见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。 |
| `ALIYUN::PrivateLink::VpcEndpoint` | 服务使用方 | 在自身 VPC 创建终端节点并在指定交换机生成 ENI；已知 `ServiceId` 或 `ServiceName` 且消费侧网络、安全组就绪时选择。详见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。 |

## 配置条件

- **复用已有还是同栈新建**：已有负载均衡、VPC、交换机、安全组、账号 ID 与外部已发布服务用参数传入，不为已有对象重复创建资源；本栈新建的服务、挂载关系与终端节点用资源声明并以引用连接。外部输入的参数类型与必填性表达见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。
- **内联还是独立挂载**：创建服务时后端已确定，用 `VpcEndpointService.Resource` 内联列表；向已有服务增量挂载或单独管理挂载关系，用 `VpcEndpointServiceAttachment`。同一后端只在其中一处声明，避免重复挂载与配置漂移。
- **后端类型**：产品指南支持公网/私网 NLB、公网/私网 ALB 与按量付费私网 CLB（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。服务级 `ServiceResourceType`、内联 `Resource[].ResourceType` 与 Attachment 的 `ResourceType` 不是同一枚举，不能互相回填；各字段取值与挂载方式见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)和[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。
- **终端节点类型是否填写**：`EndpointType` 可选、创建后不可更新；官方中文 schema 仅列 `Interface`（对应 `slb`/CLB）。非 CLB 后端按目标 schema 核对是否填写，查不到依据保持不填；不照抄 `Interface` 到 ALB/NLB、不臆造未列取值；变更按不可更新属性处理。详见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。
- **地域与客户端位置**：产品支持同地域与跨地域连接，终端节点与终端节点服务可部署在不同地域；本地数据中心客户端须先用组网产品接入 VPC，本组资源不创建这段连接。消费侧判断见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)，跨地域的提供方可用区要求见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。
- **字段核对**：按对应资源定义核对枚举。搜索失败时直接查下列链接，网络故障时使用已核实字段，标明待确认项。
- **同栈还是跨栈**：同栈消费侧用 `Fn::GetAtt` 引用服务的 `ServiceId` 或 `ServiceName`；跨栈、跨账号或接入外部服务时由对端把服务 ID 或名称作为参数传入，不在消费栈重复声明提供方资源。
- **责任边界**：跨账号接入需同时满足提供方白名单授权与连接被接受；仅创建终端节点不代表连接可用。可用区须在终端节点服务提供服务的可用区内选择，并与所选交换机可用区一致；高可用建议两侧都使用多可用区。详见[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。

完整字段定义分别见[VpcEndpointService schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[VpcEndpointServiceAttachment schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)与[VpcEndpoint schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。

ROS 模板结构校验只能核对类型、引用和字段形状，不能验证白名单生效、审批完成、库存、IP 余量、可用区实际可用或端到端连通性。
