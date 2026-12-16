# 发布终端节点服务（ALIYUN::PrivateLink::VpcEndpointService）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

终端节点服务是服务提供方发布私网服务的入口：声明后端服务资源、账号白名单、连接审批、默认连接带宽与计费方。服务使用方凭白名单内的账号创建终端节点发起连接。本资源只创建服务发布关系，不创建后端负载均衡实例。资源定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。

## 何时采用

- 提供方需要把一个支持 PrivateLink 的后端资源发布给其他 VPC 或账号使用，并希望集中控制授权、审批、带宽与付费方。
- 后端在创建服务时已确定且生命周期一致，可在 `Properties.Resource` 列表中一次性内联声明。
- 后端稍后才确定、需要向已有服务增量添加，或挂载关系要独立管理时，改用[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- 仅消费外部服务时不声明本资源：访问已集成私网连接的阿里云服务时指定阿里云服务名称，接入其他账号已发布的自建服务时使用对端提供的 `ServiceId` 或 `ServiceName`。是否发布先按[接入对象选型](knowledge://clouds/aliyun/products/privatelink/choose-access-scenario.md)判断，终端节点配置见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 依赖与引用

- 后端实例必须已经存在、支持 PrivateLink，并位于终端节点服务所在地域。已有实例 ID 与所在可用区用参数传入，不要写死业务实例 ID。
- 跨账号使用方需先加入 `User` 白名单。若 `AutoAcceptEnabled` 为 `false`，连接还需提供方审批；白名单与自动接受是两类不同前提。
- 同栈消费侧可用 `Fn::GetAtt` 引用本资源的 `ServiceId` 或 `ServiceName`；跨栈或跨账号时把服务标识作为参数传给使用方栈，不在消费栈重复声明服务。
- 先创建服务并完成后端挂载，再让终端节点接入。若终端节点与挂载资源分别引用服务而没有隐式先后，需要顺序时在终端节点上显式依赖挂载资源。

## 会改变配置结论的属性

- `Resource` 是 `Properties` 下的对象列表，不是顶层平铺属性。每个实际挂载项使用 `Properties.Resource[].ZoneId`、`Properties.Resource[].ResourceId`、`Properties.Resource[].ResourceType`，三者不能提升为服务顶层属性。官方定义限制一个终端节点服务最多 20 个服务资源，单次请求最多添加 10 个；三个必填项均为 String，列表项字段创建后不可更新，变更需替换资源。把 `Resource` 整体作为外部输入按 Json 传入时，列表项内这三个必填字段仍须由调用方在取值中补齐，不能因整体传入而省略。
- `ResourceType` 常见示例为 `slb`（CLB）；其他后端类型与组合先查目标 schema。不要用服务级 `ServiceResourceType` 替代列表项字段。
- `User` 是账号 ID 白名单列表，最多 20 个账号；属性名不是 `UserId`，单个账号授权也写成单元素列表。
- `AutoAcceptEnabled` 为 Boolean：`true` 自动接受终端节点连接，`false`（默认值）表示需要提供方人工审批。
- `ConnectBandwidth` 是默认连接带宽峰值，取值 100~1024，单位 Mbit/s。
- `Payer` 取 `Endpoint`（费用由使用方承担）或 `EndpointService`（费用由提供方承担），创建后不可更新。
- `ServiceResourceType` 是 `Properties` 顶层的服务级属性，官方定义为可选，常见示例包括 `slb`、`alb`、`nlb`、`gwlb`，创建后不可更新。它与 `Resource[].ResourceType` 层级不同，不能相互替代或平铺；用户只指定后端实例类型时写列表项字段即可，仅在业务明确要求服务级类型时设置；完整枚举与版本差异以目标 schema 为准。
- `ZoneAffinityEnabled` 为 Boolean 的服务级开关，表示是否支持可用区就近解析（同可用区优先）：`true` 支持，`false`（默认值）不支持。创建后允许更新，可原地开启，无需替换服务或重挂后端。它与“使用方可用区须与后端可用区有交集”是两个独立条件：交集决定能否建立接入，开关决定域名是否就近解析；开启条件与排查顺序见下文「可用区就近解析：开启条件与排查顺序」。
- `ServiceDescription` 为 String 类型的服务描述文本，长度 2~256 个字符，以英文字母或汉字开头，允许更新；对应输入参数应为 String 而不是 Json，完整字符约束见官方资源文档。
- `DeletionForce` 控制仍有连接时是否强制删除服务；`ResourceGroupId` 与 `Tags` 按治理需要设置，均不必默认补齐。

`Fn::GetAtt` 可获取 `ServiceId`、`ServiceName`、`ServiceDomain`、`ServiceDescription`、`MinBandwidth`、`MaxBandwidth`、`Arn`。`ServiceId` 与 `ServiceName` 由服务创建后生成，不能在创建前臆造固定值。

## 可用区就近解析：开启条件与排查顺序

典型场景：提供方发布自建服务后，使用方在多个可用区创建终端节点，期望访问优先落在同可用区后端，但实际解析或转发路径不符预期。此时先分清两个独立条件，再按顺序排查，不要直接替换服务或重挂后端。

两个独立条件：

- **可用区交集**：使用方 `VpcEndpoint.Properties.Zone[].ZoneId` 与服务后端所在可用区有交集，决定哪些可用区能建立接入，见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。满足交集不代表已开启就近解析，开启开关也不能弥补缺失的交集。
- **同可用区优先开关**：服务侧 `ZoneAffinityEnabled` 决定服务是否支持就近解析（默认 `false` 即不支持）；服务侧支持后，使用方还要在接口终端节点上开启同可用区优先。两侧独立设置，缺一不会就近。

排查顺序（先既有前提，后开关）：

1. **白名单与审批**：服务 `User` 白名单包含使用方账号；`AutoAcceptEnabled` 默认 `false`，连接需提供方审批，确认连接已被接受。这两项不成立时问题与就近解析无关。
2. **后端与交集**：后端资源已挂载且健康，终端节点所选可用区与后端可用区有交集，对应 `VSwitchId` 属于该可用区且位于终端节点 VPC。发往某可用区 ENI 的请求由 PrivateLink 转发至提供方相同可用区的服务资源，见[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。交集成立只说明能接入，不代表域名会就近解析。
3. **服务侧开关**：检查 `ZoneAffinityEnabled`。仍为默认 `false` 时不支持就近解析，多可用区访问不优先同可用区后端属预期行为；业务需要同可用区优先时，由提供方将该属性原地更新为 `true`（允许更新），无需替换终端节点服务、重挂后端资源或重建终端节点。注意与创建后不可更新的 `Payer`、`ServiceResourceType` 区分，不要把解析偏好问题误判为必须重建服务的变更。
4. **使用方侧开关**：服务支持同可用区优先后，使用方在接口终端节点上开启同可用区优先。开启后，从终端节点 ENI 所在可用区用终端节点域名访问时，云解析 DNS 优先返回该可用区 ENI 的 IP；从没有终端节点 ENI 的可用区访问，或未开启时，返回所有终端节点可用区可用的 ENI IP，见[服务发布与共享](https://help.aliyun.com/zh/privatelink/share-your-service/)。该开关属于终端节点侧：`CreateVpcEndpoint` API 提供 `ZoneAffinityEnabled`（Boolean，默认 `false`），而 ROS `VpcEndpoint` 资源属性摘要未列出该属性；不要把服务侧属性照搬进终端节点 `Properties`，ROS 支持情况以目标 schema 为准，不支持时经控制台或 API 配置。
5. **实测验证**：变更后以实际域名解析结果与访问路径核对是否符合预期；完整解析与回退行为（包括同可用区无可用后端时如何解析）以官方文档核对并实测，不臆断具体转发路径或承诺固定命中某一后端。

就近解析生效需要服务侧支持、使用方开启、且从有终端节点 ENI 的可用区访问三者同时成立；只改一侧开关或从无 ENI 的可用区访问，都会表现为“开了却不就近”。该开关与 `AutoAcceptEnabled`（连接审批）、`Payer`（付费方）是彼此独立的配置，排查时不要混为一谈。

## 容易踩什么坑

- 把 `ResourceId`、`ResourceType`、`ZoneId` 平铺到服务顶层，或把 `ServiceResourceType` 与 `Resource[].ResourceType` 混用，均与 schema 层级不符。
- 服务侧 `Resource[].ZoneId` 是后端实例所在可用区，使用方 `VpcEndpoint` 的 `Zone[].ZoneId`/`VSwitchId` 是终端节点 ENI 所在可用区；二者是不同资源的输入，可用区交集要求不代表两侧取值相同，排查配置时不要把一侧的可用区或交换机输入照搬到另一侧。
- 把 `User` 写成 `UserId`、单个账号字符串或对象，均不是账号白名单列表写法。
- 同一后端既写在内联 `Resource` 又声明 Attachment，会造成重复挂载与配置漂移。
- `Payer` 与 `ServiceResourceType` 创建后不可更新，创建前需确认业务决策。
- 就近解析不符预期时直接替换服务或重挂后端：`ZoneAffinityEnabled` 允许原地更新，先按上文排查顺序核对前提与两侧开关；替换服务或重挂后端解决的是其他变更，不解决解析偏好问题。
- 服务输入的类型映射、必填性、显式绑定与返回属性核对见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。
- 默认补加服务顶层可选属性：顶层必填性与 `Resource`、`Tags` 列表项必填字段的边界见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，不要按“可选”反推必须逐项补齐。
- 服务创建成功不代表跨账号连接可用：还需白名单、审批、后端健康、可用区匹配与实际网络权限。

## 来源

- [ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。
- [ROS 模板参数（Parameters）语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：参数 `Type` 支持 String、Number、Boolean、Json 等，`AllowedValues` 为允许取值列表；`Required` 仅在前端体现效果、不影响参数验证，未传值且无 `Default` 时报错。
- [VpcEndpointServiceProps（ROS CDK）](https://cdk.alibabacloud.com/typescript/ROS-CDK-privatelink/Structs/VpcEndpointServiceProps/)。
- [服务发布与共享](https://help.aliyun.com/zh/privatelink/share-your-service/)（两侧同可用区优先开关与解析行为）、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- [CreateVpcEndpoint API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-createvpcendpoint)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)（核对终端节点侧属性支持情况）。
