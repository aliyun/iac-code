# 终端节点服务配置迁移（ALIYUN::PrivateLink::VpcEndpointService）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

本页处理已发布的终端节点服务随 ROS 模板迁移时的服务级配置调整，重点是仅修改 `DeletionForce`。官方 ROS 属性表把 `DeletionForce` 标注为 Boolean、可选且允许更新：`true` 为强制删除，`false` 为不强制删除。英文资源摘要说明其含义是即使存在终端节点连接也删除终端节点服务，并标注 `False` 为默认值；中文属性表未标注默认值，两者也未描述删除时的连带范围。本页只把已核对信息用于更新判断，不推断缺失语义。字段层级、其他输入与返回属性见[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)，发布前提与运维边界见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)。

## 何时采用

- 已有终端节点服务由 ROS 管理，模板迁移后仍由 `ALIYUN::PrivateLink::VpcEndpointService` 管理同一发布入口，目标只是把 `DeletionForce` 调整为 `true` 或 `false`。
- 本次请求只改变删除策略，不希望把已发布的后端、挂载关系、白名单、审批、带宽和消费侧连接一并重建。
- 需要判断这是原地更新、服务重建，还是一次会影响后端、挂载或消费侧连接的删除操作。
- 不适用于后端实例更换、挂载目标变更、计费方或服务级资源类型等不可原地改写的迁移；独立挂载的后端、可用区或挂载目标变更见[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)，其余变更另行按对应字段和资源规划。

## 删除策略与保护边界

- **字段归属**：`DeletionForce` 是 `ALIYUN::PrivateLink::VpcEndpointService` 的服务顶层 Boolean 属性，不写入 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment`，也不是消费侧 `ALIYUN::PrivateLink::VpcEndpoint` 的输入。
- **仅调整开关**：官方属性表显示 `DeletionForce` 允许更新。若本次差异只有该开关，按原地更新处理，不要仅为了在 `false` 与 `true` 之间切换就把服务重建当作默认迁移路径；保持服务资源逻辑 ID、`ServiceId`/`ServiceName` 输出和下游引用稳定。
- **开关不是保护**：`DeletionForce` 只表达删除行为，不是保留既有后端、挂载、白名单或消费侧连接的配置。开启 `true` 不代表安全迁移，也不代表删除服务时这些对象会被保留；`false` 也不是覆盖这些对象的通用删除保护。
- **未请求变更保持原状**：迁移时保留未请求变更的 `User`、`AutoAcceptEnabled`、`ConnectBandwidth`、`ServiceDescription`、`ResourceGroupId`、`Tags` 以及挂载配置，不在调整删除策略时顺手清空、重命名或改绑。
- **挂载方式不迁移切换**：内联 `Resource` 与独立 `ALIYUN::PrivateLink::VpcEndpointServiceAttachment` 的选择仍按后端确定时机和生命周期判断，同一后端只保留一种方式。字段层级与不可更新边界见[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。
- **重建边界**：`ServiceId`/`ServiceName` 由服务创建后返回；若业务确需删除并重建服务，不能假设旧标识、白名单、审批、带宽和挂载配置自动保留，需按新服务核对、恢复并同步消费方。
- **不承诺无损迁移**：模板结构校验和属性更新成功不等于后端健康、连接可用或业务无损；若后续确实要删除服务，先核对官方删除语义并确认消费侧影响。

## 变更分流

| 迁移中的变更 | 判断 |
| --- | --- |
| 只调整 `DeletionForce` | 按原地更新处理；其余字段与挂载配置保持现状。 |
| 同时调整 `User`、`ServiceDescription`、`ConnectBandwidth`、`AutoAcceptEnabled`、`ZoneAffinityEnabled`、`Tags` 或 `ResourceGroupId` | 这些字段官方标注允许更新；仅按明确请求调整，未请求项保持原值。 |
| 同时调整 `Payer` 或 `ServiceResourceType` | 官方标注不允许更新；不能与删除策略混为一次原地调整，先按替换或另建目标服务规划并核对官方更新语义。 |
| 改写内联 `Resource[]` 项内字段或独立挂载字段 | 项内挂载字段不可更新；内联条目按挂载替换或重新挂载规划，独立挂载按[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)分流，不在旧条目上假定可原地改写。 |
| 本次确实要删除服务 | `DeletionForce` 只决定是否强制；删除影响、状态确认与操作顺序以官方删除语义为准。 |

## 处理顺序

1. **建立基线**：记录服务标识、白名单、审批开关、带宽、资源组、标签、挂载方式与后端清单，并确认消费侧当前依赖的是 `ServiceId` 还是 `ServiceName`。
2. **隔离差异**：只把明确请求的变更写入迁移后的期望配置；未请求字段按现状表达，不把未知、空值或另一资源的输入当作保留值。
3. **选择路径**：仅改 `DeletionForce` 时按原地更新；不可更新字段或挂载字段的变化另走对应规划，不和删除策略混在一次判断里。
4. **应用后复核**：用实际服务属性、挂载状态和连接状态核对期望配置；结构校验只能确认模板表达，不能证明权限、审批、后端健康或端到端连通性。

## 容易踩什么坑

- 只因 `DeletionForce` 从 `false` 改为 `true`（或反向调整）就重建服务，导致发布入口、后端挂载和消费侧连接被不必要地扩大变更。
- 把 `true` 当作“保护既有后端、挂载和连接”或“安全删除”；它是更激进的删除行为开关，不是保留策略。
- 把 `false` 理解为所有关联资源都不会受删除影响；中文口径默认值与完整删除语义需按目标版本官方定义核对。
- 迁移模板时删除或改写未请求变更的白名单、审批、带宽、资源组、标签或挂载配置，把一次原地更新扩大成业务变更。
- 把 `DeletionForce` 写到独立挂载或终端节点资源上，或与 `Payer`、`ServiceResourceType`、挂载项内字段混在一起，误以为都可原地更新。
- 依据单一摘录推断默认值或连带删除范围，未回查目标版本官方删除语义。
- 仅凭模板校验或更新成功就宣称无损迁移，未复核服务属性、挂载和消费侧连接状态。

## 来源

- [ALIYUN::PrivateLink::VpcEndpointService ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：`DeletionForce` 为 Boolean、可选、允许更新，`true` 强制删除，`false` 不强制删除；`Payer`、`ServiceResourceType` 不允许更新，服务级属性与 `Resource[]` 项内字段的可更新性分层。
- [ALIYUN::PrivateLink::VpcEndpointService 英文 ROS 文档](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpointservice)：`DeletionForce` 表示即使存在终端节点连接也删除终端节点服务，`False` 为默认值。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)：提供方发布服务并挂载后端、白名单与连接审批的业务关系。
- 相关页：[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)、[核对服务输入与返回](knowledge://clouds/aliyun/products/privatelink/configure-service-inputs.md)、[挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)、[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)、[服务资源挂载迁移与既有资源保护](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint-service-attachment.md)。
