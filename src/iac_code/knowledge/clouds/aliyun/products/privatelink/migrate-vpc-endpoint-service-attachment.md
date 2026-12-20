# 服务资源挂载迁移与既有资源保护（ALIYUN::PrivateLink::VpcEndpointServiceAttachment）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页处理既有终端节点服务已通过 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 独立挂载后端后的模板迁移：更换后端、可用区或目标服务时，先把挂载替换与终端节点服务、后端实例、消费侧终端节点的处置分开，再核对需保持与需核验的对象。官方 ROS 资源正文说明该类型用于为终端节点服务添加服务资源，`ServiceId`、`ResourceId`、`ResourceType` 必填且不允许更新，`ZoneId` 可选且不允许更新，返回值仅 `ResourceId`、`ServiceId`、`ResourceType`。字段层级、类型准入争议、依赖顺序与输入/输出错位见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)；服务级配置迁移见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。

## 何时采用

- 既有独立挂载的 `ServiceId`、`ResourceId`、`ResourceType` 或 `ZoneId` 在迁移前后存在差异，需要判断是否只替换挂载关系。
- 本次要换后端、换可用区或改挂到另一个终端节点服务，但不希望把未请求变更的服务配置、后端实例、其他挂载或消费侧引用一并重建。
- 准备删除或重建挂载、服务、后端或终端节点前，需要区分挂载处置、服务处置、后端处置和消费侧切换，并核对官方删除与连接语义。
- 只调整服务级 `DeletionForce` 时改读[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)；消费侧终端节点的可用区、交换机或指定 IP 迁移改读[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。

## 逐项比对不可更新差异

| 比对项 | 官方边界 | 迁移判断 |
| --- | --- | --- |
| `ServiceId` | 必填，不允许更新。 | 目标服务不同即按挂载替换规划；是否复用、另建或替换服务另行分流，不由挂载替换自动决定。 |
| `ResourceId` | 必填，不允许更新。 | 后端标识不同即按挂载替换规划；后端实例自身的创建、变更或删除属于后端资源处置。 |
| `ResourceType` | 必填，不允许更新；中文资源表列出 `slb`（CLB）、`alb`（ALB）、`nlb`（NLB）。 | 类型不同即按挂载替换规划，并确认目标后端属于目标 schema 支持的类型；其他类型须另有官方挂载依据。 |
| `ZoneId` | 可选，不允许更新；英文摘要把 ALB、NLB、GWLB 实例列为需提供的条件。 | 可用区不同即按挂载替换规划；是否条件必填按目标 schema 核对，并确认其与目标后端实际可用区一致。 |

任一项存在差异，都不要在既有挂载资源上原地改字段，而按“删除旧挂载关系、创建新挂载关系”的挂载替换规划。挂载只管理终端节点服务与后端的挂载关系，不创建后端；`Fn::GetAtt` 仅返回 `ResourceId`、`ServiceId`、`ResourceType` 三项标识，不返回连接状态、后端健康或删除范围。`gwlb` 只作为英文摘要的 `ZoneId` 条件与版本准入旁证，不因此加入本资源 `ResourceType` 取值，争议细节见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。

## 挂载、服务、后端与消费侧处置分流

| 迁移差异或请求 | 处置判断 |
| --- | --- |
| 换 `ResourceId`、`ZoneId`、`ResourceType`，服务自身配置不变 | 只按挂载替换规划；新后端须已存在、支持 PrivateLink、与服务同地域，且类型和可用区匹配。旧后端去留由负载均衡资源和业务单独决定。 |
| 换 `ServiceId`，目标服务已存在且自身配置不变 | 挂载按新 `ServiceId` 重新声明；不因此重建服务资源、白名单、审批或消费侧引用。 |
| 目标服务自身要改 `Payer`、`ServiceResourceType` 等不可更新字段 | 不属于挂载处置；按服务替换或另建规划，见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。 |
| 目标服务变化且既有终端节点仍指向旧服务 | `ALIYUN::PrivateLink::VpcEndpoint` 的 `ServiceId`/`ServiceName` 创建后不可更新，不能指望挂载替换自动切换消费侧；确需切换时另行按[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)规划并同步客户端。 |
| 要删除或重建终端节点服务、后端实例或终端节点 | 独立决策；分别核对对应官方删除语义与连接影响，见下文核验清单。 |
| 未请求变更的服务配置、后端、其他挂载或消费侧引用 | 不纳入重建，按现状表达；不为挂载替换顺手清空、重命名或改绑。 |

- **`DeletionForce` 归属**：它是 `ALIYUN::PrivateLink::VpcEndpointService` 的服务级删除行为开关，不是挂载输入，也不是保留后端、挂载或消费侧连接的保护开关；取值语义见[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)。
- **挂载方式**：内联 `Resource` 与独立挂载方式不因迁移互相切换，同一后端仍只保留一种方式；选择条件见主参考。

## 替换前后需保持的未请求对象

建立基线时记录服务 `ServiceId`/`ServiceName` 与服务级配置、全部挂载的逻辑 ID 与四个挂载字段、后端资源归属与自身配置、消费侧终端节点对 `ServiceId` 还是 `ServiceName` 的引用、既有依赖与参数绑定、连接与 DNS 状态。

- **终端节点服务**：未请求变更时保持服务资源逻辑 ID、`ServiceId`/`ServiceName` 输出和下游引用；`User`、`AutoAcceptEnabled`、`ConnectBandwidth`、`ServiceDescription`、`ResourceGroupId`、`Tags`、`Payer`、`ServiceResourceType`、`ZoneAffinityEnabled` 等按原值表达。允许更新的字段也只在明确请求时调整。
- **后端与挂载**：未在本次请求中的 CLB/ALB/NLB 实例不由挂载迁移创建、删除或改配；已有实例 ID 与可用区继续用参数或上游输出表达。未被请求变更的其他挂载条目保持原值，不因迁移顺手删除。
- **消费侧引用**：终端节点资源逻辑 ID、`ServiceId`/`ServiceName` 绑定、`VpcId`、`Zone`、安全组、`EndpointId`/`EndpointDomain`/`ZoneDomains` 输出和依赖这些输出的客户端配置，未请求时不改绑、不重命名、不重复创建。
- **模板引用与输出**：同栈服务标识继续用 `Fn::GetAtt` 读取服务资源返回；已有外部输入用原参数或引用表达。导出挂载信息只用本资源返回的 `ResourceId`、`ServiceId`、`ResourceType`，不用 `Ref`、输入参数、只读查询字段或另一资源返回代替。
- 多处引用同一新值时核对是否都指向同一后端或服务，不混用新旧参数；逐项回读迁移后模板，确认没有把未知值、空值或另一资源的输入当作保留值写回。

## 官方操作语义与待核验项

1. **添加前提**：官方 API 要求添加服务资源前终端节点服务处于 `Active`，且同一终端节点服务下不支持并发添加服务资源；多个挂载同时迁移时按顺序规划。
2. **移除语义**：官方业务文档说明，从终端节点服务移除服务资源不会删除对应资源实例；若服务资源已被终端节点可用区关联，不支持直接删除，需先断开终端节点连接。
3. **可用区资源替换**：官方控制台路径对 CLB、NLB、ALB 支持在终端节点连接未断开时替换可用区服务资源。平滑迁移先新建终端节点可用区 ENI、连接新服务资源并把新 ENI IP 加入 DNS，再移除旧 IP，待存量业务结束后断开旧资源；强制迁移会直接移除原服务资源并可能中断业务流量。ROS 挂载替换是否等同该控制台平滑路径未由 ROS 资源正文证实，需按目标版本资源定义与实际部署行为核验。
4. **服务删除**：官方要求删除终端节点服务前先拒绝并断开所有已连接的接口终端节点，再移除服务资源并删除服务；删除会永久中断关联连接且不可恢复，与挂载替换分开规划。
5. **运行前提与复核**：核对目标服务与后端同地域、类型准入、可用区匹配、后端健康、白名单与审批状态、账号权限、终端节点连接、DNS 解析和端到端访问。新挂载创建后，先用三项返回标识逐项核对期望，再按已核验语义处理旧挂载、后端或服务。模板结构校验、资源创建或删除成功不证明业务无损；未证实语义标注待核验，不承诺无损迁移。

## 容易踩什么坑

- 在既有挂载上直接改 `ServiceId`、`ResourceId`、`ResourceType` 或 `ZoneId`，把官方标注的不可更新字段当作原地更新。
- 因更换挂载目标而默认重建终端节点服务，导致服务标识、白名单、审批、带宽、付费方或消费侧连接被不必要地扩大变更。
- 把挂载替换误解为后端实例删除或后端自动保留；后端实例去留按后端资源与明确请求决定，删除前另按官方移除语义核对。
- 目标服务变化时，假设既有终端节点会自动跟随新 `ServiceId`；消费侧切换须另行规划。
- 把 `DeletionForce` 当挂载或后端的保护开关，或把它写到挂载资源上。
- 把官方控制台的“替换服务资源”直接等同于 ROS 挂载资源替换，未核对实际执行路径、平滑/强制模式和 DNS 影响。
- 只核对模板引用，不检查服务 `Active` 状态、并发添加限制、既有连接、可用区关联和后端健康。
- 迁移时顺手清空、重命名或改绑未请求的服务配置、其他挂载或消费侧引用。
- 用输入参数、`Ref` 资源或只读查询字段代替挂载的三项返回。
- 仅凭模板校验或替换成功宣称无损迁移，未复核实际服务资源、连接、解析与访问路径。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointServiceAttachment ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)：资源用途、四个属性的必填与不可更新标注、`ResourceType` 取值和返回清单。
- [英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)：后端为 ALB、NLB 或 GWLB 实例时需提供 `ZoneId`；该摘要不把 `gwlb` 加入中文表的 `ResourceType` 取值。
- [共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)：移除服务资源不删除实例、可用区关联时需先断开连接、平滑/强制替换语义、停止提供服务前的断开与移除顺序。
- [AttachResourceToVpcEndpointService API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-attachresourcetovpcendpointservice)：服务须为 `Active`，同一终端节点服务下不支持并发添加服务资源。
- [DeleteVpcEndpointService API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-deletevpcendpointservice)：删除终端节点服务前须断开终端节点连接并移除服务资源。
- [ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：消费侧终端节点服务关联的不可更新边界。
- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：`DeletionForce`、`Payer`、`ServiceResourceType` 的服务级归属与更新边界。
- 相关：[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)、[终端节点服务配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service.md)、[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
