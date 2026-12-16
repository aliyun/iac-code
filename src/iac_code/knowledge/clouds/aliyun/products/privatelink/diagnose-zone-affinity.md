# 排查可用区就近解析（PrivateLink）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

何时采用：提供方已发布自建服务，使用方在多个可用区创建终端节点，期望访问优先落在同可用区后端，但实际解析或转发路径不符预期。此时先分清两个独立条件，再按顺序排查，不要直接替换终端节点服务或重挂后端。服务侧属性与发布前提见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)，使用方结构见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 两个独立条件

- **可用区交集**：使用方 `VpcEndpoint.Properties.Zone[].ZoneId` 与服务后端所在可用区有交集，决定哪些可用区能建立接入。满足交集不代表已开启就近解析，开启开关也不能弥补缺失的交集。
- **同可用区优先开关**：服务侧 `ZoneAffinityEnabled` 决定服务是否支持就近解析（默认 `false` 即不支持）；服务侧支持后，使用方还要在接口终端节点上开启同可用区优先。两侧独立设置，缺一不会就近。

## 排查顺序（先既有前提，后开关）

1. **白名单与审批**：先确认使用方账号已在 `User` 白名单、连接已被接受（字段语义见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)）；这两项不成立时问题与就近解析无关。
2. **后端与交集**：后端资源已挂载且健康，终端节点所选可用区与后端可用区有交集，对应 `VSwitchId` 属于该可用区且位于终端节点 VPC。发往某可用区 ENI 的请求由 PrivateLink 转发至提供方相同可用区的服务资源，见[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。交集成立只说明能接入，不代表域名会就近解析。
3. **服务侧开关**：检查 `ZoneAffinityEnabled`。仍为默认 `false` 时不支持就近解析，多可用区访问不优先同可用区后端属预期行为；业务需要同可用区优先时，由提供方将该属性原地更新为 `true`（允许更新），无需替换终端节点服务、重挂后端资源或重建终端节点。注意与创建后不可更新的 `Payer`、`ServiceResourceType` 区分，不要把解析偏好问题误判为必须重建服务的变更。
4. **使用方侧开关**：服务支持同可用区优先后，使用方在接口终端节点上开启同可用区优先。开启后，从终端节点 ENI 所在可用区用终端节点域名访问时，云解析 DNS 优先返回该可用区 ENI 的 IP；从没有终端节点 ENI 的可用区访问，或未开启时，返回所有终端节点可用区可用的 ENI IP，见[服务发布与共享](https://help.aliyun.com/zh/privatelink/share-your-service/)。该开关属于终端节点侧：`CreateVpcEndpoint` API 提供 `ZoneAffinityEnabled`（Boolean，默认 `false`），而 ROS `VpcEndpoint` 资源属性摘要未列出该属性；不要把服务侧属性照搬进终端节点 `Properties`，ROS 支持情况以目标 schema 为准，不支持时经控制台或 API 配置。
5. **实测验证**：变更后以实际域名解析结果与访问路径核对是否符合预期；完整解析与回退行为（包括同可用区无可用后端时如何解析）以官方文档核对并实测，不臆断具体转发路径或承诺固定命中某一后端。

## 结论与易错边界

- 就近解析生效需要服务侧支持、使用方开启、且从有终端节点 ENI 的可用区访问三者同时成立；只改一侧开关或从无 ENI 的可用区访问，都会表现为“开了却不就近”。
- 该开关与 `AutoAcceptEnabled`（连接审批）、`Payer`（付费方）是彼此独立的配置，排查时不要混为一谈。
- 服务侧与使用方可用区字段属于不同资源，交集要求不代表两侧取值相同；字段绑定见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)。

## 来源

- [服务发布与共享](https://help.aliyun.com/zh/privatelink/share-your-service/)（两侧同可用区优先开关与解析行为）、[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- [CreateVpcEndpoint API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-createvpcendpoint)、[ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)（核对终端节点侧属性支持情况）。
- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)（`ZoneAffinityEnabled`、`Payer`、`ServiceResourceType` 的取值与允许更新标注）。
