# 发布终端节点服务（ALIYUN::PrivateLink::VpcEndpointService）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

终端节点服务是服务提供方发布私网服务的入口：声明后端服务资源、账号白名单、连接审批、默认连接带宽与计费方。服务使用方凭白名单内的账号创建终端节点发起连接。本资源只创建服务发布关系，不创建后端负载均衡实例。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。

## 何时采用

- 提供方需要把一个支持 PrivateLink 的后端资源发布给其他 VPC 或账号使用，并希望集中控制授权、审批、带宽与付费方。
- 后端在创建服务时已确定且生命周期一致，可在 `Properties.Resource` 列表中一次性内联声明。
- 后端稍后才确定、需要向已有服务增量添加，或挂载关系要独立管理时，改用[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- 仅消费外部已发布服务时，不声明本资源；直接把对端提供的 `ServiceId` 或 `ServiceName` 传给终端节点，见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 依赖与引用

- 后端实例必须已经存在、支持 PrivateLink，并位于终端节点服务所在地域。已有实例 ID 与所在可用区用参数传入，不要写死业务实例 ID。
- 跨账号使用方需先加入 `User` 白名单。若 `AutoAcceptEnabled` 为 `false`，连接还需提供方审批；白名单与自动接受是两类不同前提。
- 同栈消费侧可用 `Fn::GetAtt` 引用本资源的 `ServiceId` 或 `ServiceName`；跨栈或跨账号时把服务标识作为参数传给使用方栈，不在消费栈重复声明服务。
- 先创建服务并完成后端挂载，再让终端节点接入。若终端节点与挂载资源分别引用服务而没有隐式先后，需要顺序时在终端节点上显式依赖挂载资源。

## 会改变配置结论的属性

- `Resource` 是 `Properties` 下的对象列表，不是顶层平铺属性。每个实际挂载项使用 `Properties.Resource[].ZoneId`、`Properties.Resource[].ResourceId`、`Properties.Resource[].ResourceType`，三者不能提升为服务顶层属性。官方定义限制一个终端节点服务最多 20 个服务资源，单次请求最多添加 10 个；列表项字段创建后不可更新，变更需替换资源。
- `ResourceType` 常见示例为 `slb`（CLB）；其他后端类型与组合先查目标 schema。不要用服务级 `ServiceResourceType` 替代列表项字段。
- `User` 是账号 ID 白名单列表，最多 20 个账号；属性名不是 `UserId`，单个账号授权也写成单元素列表。
- `AutoAcceptEnabled` 为 Boolean：`true` 自动接受终端节点连接，`false` 表示需要提供方人工审批。
- `ConnectBandwidth` 是默认连接带宽峰值，取值 100~1024，单位 Mbit/s。
- `Payer` 取 `Endpoint`（费用由使用方承担）或 `EndpointService`（费用由提供方承担），创建后不可更新。
- `ServiceResourceType` 是 `Properties` 顶层的服务级属性，常见示例包括 `slb`、`alb`、`nlb`、`gwlb`，创建后不可更新。它与 `Resource[].ResourceType` 层级不同，不能相互替代或平铺；用户只指定后端实例类型时先写列表项字段，仅在明确要求服务级类型或目标 schema 要求时设置该属性。
- `ZoneAffinityEnabled` 控制可用区就近解析；`DeletionForce` 控制仍有连接时是否强制删除服务；`ResourceGroupId` 与 `Tags` 按治理需要设置，均不必默认补齐。

`Fn::GetAtt` 可获取 `ServiceId`、`ServiceName`、`ServiceDomain`、`ServiceDescription`、`MinBandwidth`、`MaxBandwidth`、`Arn`。`ServiceId` 与 `ServiceName` 由服务创建后生成，不能在创建前臆造固定值。

## 容易踩什么坑

- 把 `ResourceId`、`ResourceType`、`ZoneId` 平铺到服务顶层，或把 `ServiceResourceType` 与 `Resource[].ResourceType` 混用，均与 schema 层级不符。
- 把 `User` 写成 `UserId`、单个账号字符串或对象，均不是账号白名单列表写法。
- 同一后端既写在内联 `Resource` 又声明 Attachment，会造成重复挂载与配置漂移。
- `Payer` 与 `ServiceResourceType` 创建后不可更新，创建前需确认业务决策。
- 服务创建成功不代表跨账号连接可用：还需白名单、审批、后端健康、可用区匹配与实际网络权限。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。
- [VpcEndpointServiceProps（ROS CDK）](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceProps/)。
- [服务发布与共享](https://help.aliyun.com/zh/privatelink/share-your-service/)。
