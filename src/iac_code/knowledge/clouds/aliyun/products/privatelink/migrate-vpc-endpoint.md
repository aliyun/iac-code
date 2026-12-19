# 终端节点配置迁移（ALIYUN::PrivateLink::VpcEndpoint）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

官方 ROS 资源属性表把 `ALIYUN::PrivateLink::VpcEndpoint` 的 `Zone` 列表标注为“允许更新”，同时把列表项内的 `ZoneId`、`VSwitchId`、`Ip` 标注为“不允许更新”。迁移已有终端节点模板时，若要把某个已接入可用区改到另一台交换机或改用指定私网 IP，不能因为在 `Zone` 上看到“允许更新”就直接原地改写条目字段。完整定义见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)；创建时的结构与依赖见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 迁移判断速查

| 想做的变更 | 迁移判断 |
| --- | --- |
| 新增可用区 | 属于 `Zone` 列表成员调整，可按添加可用区处理；仍须核对可用区交集、交换机归属、地址与安全组。 |
| 移除可用区 | 属于 `Zone` 列表成员调整，可按删除可用区处理；先确认剩余可用区满足高可用与业务连续性。 |
| 改写既有条目的 `ZoneId` | 项内字段不可更新；按“移除旧可用区成员、加入目标可用区成员”或替换终端节点规划，不在旧条目上原地改字段。 |
| 改写既有条目的 `VSwitchId` 或 `Ip` | 项内字段不可更新；同可用区内应先移除旧条目再加入携带新 `VSwitchId`（需要固定地址时填写 `Ip`）的条目，或替换终端节点。 |
| 调整每区私网 IP 数量或 `ZonePrivateIpAddressCount` | 不是可用区成员或指定 IP 迁移：官方属性表仅允许取 `1` 且标注不允许更新；多地址需求另行核对官方[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)或其他官方文档中的已证实方案，不用该字段扩缩。 |
| 更换 `VpcId`、`ServiceId`/`ServiceName` | 资源顶层不可更新字段；属于按替换终端节点规划的另一类变更，不混入可用区或 IP 迁移。 |
| 调整 `SecurityGroupId`、`EndpointName`、`EndpointDescription`、`Tags` | 官方标注允许更新；仅按明确请求调整，迁移可用区或 IP 时保持原值。 |

## 何时采用

- 已有终端节点模板需要迁移配置，变更涉及 `Zone` 列表成员、条目内交换机或指定私网 IP。
- 准备把某个已接入可用区改到同可用区另一台交换机，或为该可用区指定/更换固定私网 IP。
- 需要新增或减少可用区成员，同时不影响未请求变更的服务关联、VPC、安全组和其他配置。
- 迁移前需要判断哪些字段可原地更新、哪些必须按不可更新约束规划。

## 可检查的更新判断

- `Zone` 是列表属性，官方标注允许更新，最多 10 个可用区。列表级“允许更新”覆盖的是可用区成员调整，例如新增或移除条目。
- `Zone` 列表项内的 `ZoneId`、`VSwitchId`、`Ip` 官方均标注不允许更新。`Zone` 可更新不代表这三个字段可在既有条目上原地改写。
- 判断顺序：先确认字段所在层级（资源顶层属性还是 `Zone` 列表项字段），再对照官方“允许更新”标注；“列表可更新”只说明成员可调整，“项内三字段不可更新”意味着改写既有条目不能承诺原地生效。
- 官方控制台和 API 提供“添加可用区”与“删除可用区”操作：`AddZoneToVpcEndpoint`、`RemoveZoneFromVpcEndpoint` 均为异步接口，分别可用 `ListVpcEndpointZones` 查询状态。添加时 `Creating` 表示仍在添加中，查询到该可用区才算添加完成；删除时 `Deleting` 表示仍在删除中，查询不到该可用区才算删除完成。添加接口不支持并发添加可用区，删除接口不支持并发删除可用区；添加重复可用区会返回 `EndpointZoneDuplicated`。这些是成员调整的操作边界，不改变项内三字段不可更新的事实。
- 与迁移直接相关的其他不可更新字段：`VpcId`、`ServiceId`、`ServiceName`；`EndpointType`、`ProtectedEnabled`、`ZonePrivateIpAddressCount` 同为不可更新；其中 `ZonePrivateIpAddressCount` 官方约束仅取 `1`，本页不展开创建字段含义，以官方属性表为准（`ProtectedEnabled` 引发的 STS 修改/删除拒绝见[终端节点写操作被拒](knowledge://clouds/aliyun/products/privatelink/diagnose-endpoint-sts-protection.md)）。迁移可用区或 IP 时保持它们不变；更换 VPC 或服务关联属于按替换规划的另一类变更，不要混入本次迁移。
- `SecurityGroupId`、`EndpointName`、`EndpointDescription`、`Tags` 官方标注允许更新，可原地调整；未请求变更时保持原样。

## 迁移处理方式

1. **盘点现状**：记录终端节点的资源逻辑 ID、每个 `Zone` 条目的 `ZoneId`、`VSwitchId`、`Ip`、安全组、服务关联方式、连接状态与 `EndpointDomain`/`ZoneDomains`，作为迁移前后比对基线。
2. **区分变更类型**：新增可用区条目按列表成员调整处理，仍须满足可用区交集、交换机归属与 IP 可用性；改写既有条目的 `ZoneId`、`VSwitchId` 或 `Ip` 按本页迁移路径处理，两者不要混同。
3. **选择成员调整路径**：不同可用区之间迁移且要求连续性时，先新增并验证目标可用区，再移除旧可用区；同一可用区换交换机或指定 IP 时，不能先添加同可用区新成员再删旧成员，应在受控窗口内先移除旧条目再新增携带新 `VSwitchId`（需要固定地址时填写 `Ip`）的条目，或按替换终端节点规划。列表已达上限时，先移除旧条目再加入新条目。添加与删除均为异步，等待状态确认后再执行下一步；添加接口不支持并发添加，删除接口不支持并发删除。可用 `ListVpcEndpointZones` 或等价查询确认：新增成员不再处于 `Creating` 且已出现在结果中，旧成员不再处于 `Deleting` 且已从结果中移除。
4. **无法应用时按替换规划**：官方未承诺项内字段原地更新；若成员调整无法满足容量、连接或中断窗口要求，或执行失败，则按替换/重建终端节点规划——先创建并验证新配置，再切换流量并清理旧资源，不要对同一改写反复原地重试。具体可用操作以目标资源 schema 与官方操作文档为准。
5. **保护未请求变更**：`VpcId`、`ServiceId`/`ServiceName`、未涉及的安全组与允许更新的元数据字段保持原值；同栈 `Fn::GetAtt` 引用与既有参数绑定不因迁移重命名或改绑；VPC、交换机、安全组、服务标识等已有对象继续用参数或引用表达，不在终端节点栈中重复创建。

## 迁移后复核项

- 前后基线比对：`EndpointId`、`EndpointDomain`、`ZoneDomains`、可用区/交换机/地址映射与服务标识逐项核对；重建或替换终端节点后域名可能变化，依赖这些输出的客户端配置需同步更新。
- 客户端仍使用终端节点域名访问，不直接访问交换机地址或提供方后端地址；域名与 ENI 说明见[工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- 前提复核：白名单与连接审批仍成立；新条目 `ZoneId` 与服务后端可用区有交集，`VSwitchId` 属于该可用区且位于终端节点 `VpcId` 所指 VPC；指定 `Ip` 时确认地址在目标交换机内可用且不是系统保留地址；安全组规则覆盖新 ENI。
- 官方建议接口终端节点至少选择 2 个可用区保障高可用，移除成员前先确认剩余可用区仍满足业务可用性。
- 模板或结构校验只能确认类型、层级、引用与依赖，不验证地址分配、域名可用性或端到端连通性；迁移后以实际域名解析与访问路径实测核对。

## 容易踩什么坑

- 把“`Zone` 允许更新”误读为项内 `ZoneId`、`VSwitchId`、`Ip` 可原地改写，直接改既有条目并假定原地生效。
- 在同一终端节点内先添加同可用区新成员再删旧成员，触发 `EndpointZoneDuplicated`；该路径不能作为并行过渡方案。
- 在旧条目上改字段失败后反复提交同一改写，不切换到“新增新条目并处理旧条目”或替换/重建路径。
- 迁移时顺手修改 `VpcId`、`ServiceId`、`ServiceName` 等不可更新字段，把可用区迁移扩大成 VPC 或服务关联变更。
- 只改交换机不核对可用区交集、交换机归属与 IP 余量；指定 `Ip` 前不确认地址可用。
- 把 `ZonePrivateIpAddressCount` 当成修改某个可用区 IP、创建后调大或多地址扩缩的字段；它是资源顶层属性，官方仅允许 `1` 且不可更新，也不是 `Zone` 列表项字段，与指定 `Ip` 的迁移不同。
- 未复核 `EndpointDomain`/`ZoneDomains` 与实际 ENI 地址就认为客户端访问地址不变。
- 仅凭模板更新成功判断业务恢复，未重新验证连接审批、安全组与端到端连通性。

## 来源

- [ALIYUN::PrivateLink::VpcEndpoint ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：`Zone` 列表允许更新且最多 10 个可用区；项内 `ZoneId`、`VSwitchId`、`Ip` 不允许更新；`VpcId`、`ServiceId`、`ServiceName` 不可更新，`ZonePrivateIpAddressCount` 仅取 `1` 且不可更新，`SecurityGroupId`、`EndpointName`、`EndpointDescription`、`Tags` 允许更新。
- [创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)：添加/删除可用区操作、至少 2 个可用区的高可用建议、可用区、网卡与 IP 系统保留地址说明。
- [AddZoneToVpcEndpoint API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-addzonetovpcendpoint)、[RemoveZoneFromVpcEndpoint API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-removezonefromvpcendpoint)、[ListVpcEndpointZones API](https://help.aliyun.com/zh/privatelink/developer-reference/api-privatelink-2020-04-15-listvpcendpointzones)：异步添加/删除、`Creating`/`Deleting` 状态查询；添加接口不支持并发添加，删除接口不支持并发删除，重复可用区返回 `EndpointZoneDuplicated`。
- [创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)、[私网连接工作原理](https://help.aliyun.com/zh/privatelink/working-principle)。
- [同地域和跨地域接入](https://help.aliyun.com/zh/privatelink/share-your-service/)：可用区与服务后端的关系。
