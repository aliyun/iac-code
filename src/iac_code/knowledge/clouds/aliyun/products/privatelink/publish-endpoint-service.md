# 发布终端节点服务

`ALIYUN::PrivateLink::VpcEndpointService` 用于服务提供方创建终端节点服务，把后端服务资源、账号白名单、连接审批、默认连接带宽与付费方收敛为一个发布入口。服务使用方凭服务 ID 或名称发起连接；提供方与使用方可同账号、跨账号、同栈或跨栈。完整字段以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice) 为准。

创建服务时已确定后端，用内联 `Resource`。后续增量添加或独立管理时，见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/mount-service-resource.md)。使用方见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-consumer-endpoint.md)。

## 后端资源与挂载决策

- 产品指南当前支持公网/私网 NLB、公网/私网 ALB 与按量付费私网 CLB 作为服务资源；高可用时为服务配置多可用区资源，NLB/ALB 添加多可用区实例，CLB 添加主可用区不同的多个实例。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- 当前 ROS schema 摘录中，顶层 `ServiceResourceType` 常见示例为 `slb`、`alb`（摘录截断，完整取值见官方定义）；内联 `Resource[].ResourceType` 的取值未完整列出，常见示例为 `slb`；Attachment 的 `ResourceType` 为 `slb`/`alb`/`nlb`。这不是同一枚举的三个位置，不能互相回填或平铺，各字段可用取值以对应 schema 为准。
- `Resource` 是 `Properties` 下的对象列表，摘录显示单次请求最多添加 10 个、单个服务最多 20 个（摘录截断，完整上限以官方 schema 为准）；列表可整体增删，但每个列表项的 `ZoneId`、`ResourceId`、`ResourceType` 均不可更新。变更既有条目的取值应替换条目或改用独立挂载管理。属性示例：

```json
{"Resource":[{"ZoneId":{"Ref":"<可用区参数>"},"ResourceId":{"Ref":"<负载均衡参数>"},"ResourceType":"slb"}]}
```

- `ServiceResourceType` 是服务级可选属性，与 `Resource[].ResourceType` 层级不同。只指定后端实例类型时写列表项字段；明确需要服务级类型时再写 `ServiceResourceType`，并按目标 schema 确认可用取值。

## 授权、审批与付费

- 账号白名单属性名是 `User`，元素为账号 ID，最多 20 个；不存在 `UserId` 属性，单个账号也写成单元素列表。服务创建后系统会自动加入提供方账号；跨账号使用方需提供方手动配置白名单后才可发起连接。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- 控制台白名单支持账号 UID 或 `*`，但当前 ROS schema 摘录未把 `*` 列为 `User` 取值；如需通配授权，先核对目标 schema 或 API，不要把控制台能力直接写成 ROS 校验白名单。
- `AutoAcceptEnabled` 为 `true` 时自动接受连接，为 `false` 时需提供方审批；创建后修改该选项对已连接的接口终端节点无影响。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- `ConnectBandwidth` 是默认连接带宽峰值，取值 100~1024，单位 Mbps；`Payer` 在创建时确定且不可更新，取 `Endpoint` 表示使用方付费，取 `EndpointService` 表示提供方付费。
- `ZoneAffinityEnabled` 用于可用区就近解析；`DeletionForce` 影响存在连接时的删除行为。删除终端节点服务会永久中断所有关联连接，下线前先处理终端节点连接。`ResourceGroupId`、`Tags` 等治理字段按需求设置，细节见 schema。

`ServiceDescription` 长度为 2~256 个字符；完整字符构成与开头规则未在摘录中给出，以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice) 为准，不要按记忆写成校验白名单。

## 高可用与跨地域

- 跨地域共享服务时，终端节点服务的服务资源须至少部署在两个可用区，并确保每个可用区至少包含一个可自动分配的服务资源；同地域高可用也建议提供方配置多可用区资源、使用方选择至少两个可用区下的交换机。依据[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。
- 可用区、地域和后端类型支持以目标环境与[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice) 为准；模板不会验证已有实例是否支持 PrivateLink。

## 输出与引用

`Fn::GetAtt` 可取 `ServiceId`、`ServiceName`、`ServiceDomain`、`ServiceDescription`、`MinBandwidth`、`MaxBandwidth`、`Arn`。同栈消费侧用 `ServiceId` 或 `ServiceName` 建立引用；跨栈或跨账号时把其中一个输出为参数传给使用方。`ServiceName` 由服务创建后返回，不要在创建前写死。

## 连接验证

- 服务资源创建成功不代表连接可用；还需白名单、审批、后端健康与网络条件。`DeletionForce` 不能替代下线前的连接处理评估。
- 本资源位于 `ALIYUN::PrivateLink::` 命名空间；不要套用 `ALIYUN::VPC::VpcEndpointService` 历史类型的属性结构。
