# 排查终端节点修改或删除被拒（STS 托管保护）

返回主参考：[阿里云私网连接 PrivateLink](knowledge://clouds/aliyun/products/privatelink/privatelink.md)。

何时采用：已创建的 `ALIYUN::PrivateLink::VpcEndpoint` 在修改或删除等写操作中被拒绝，需要判断是否命中 STS 托管保护。先按“调用方式 → 创建时 `ProtectedEnabled` → 创建者身份”分流，再查普通授权、请求参数与错误原文；不要先改安全组、服务白名单或连接状态，也不要未经分支判断重建终端节点。创建时的结构与依赖见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。

## 官方约束（判断依据）

[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)：

- `ProtectedEnabled` 为 Boolean 可选属性，`false`（默认值）不开启托管保护；属性表标注“允许更新＝否”，即创建后不可更新。
- 官方说明该开关“STS调用方式下生效”：取 `true` 开启托管保护后，只有创建终端节点的用户才能通过 STS 方式对该终端节点进行修改或删除等操作。
- “创建终端节点的用户”须按实际创建记录与调用身份核对；未核对前不把同账号、角色名相同或另一运维身份直接等同为创建者。
- 该开关只用于终端节点写操作保护，不是服务白名单、连接审批、安全组或网络连通性问题的排障开关。

## 排查顺序

1. **先取证据**：记录失败动作、目标终端节点、实际调用身份、错误码/消息和调用方式；分类前不重复提交同一被拒请求，也不直接重建。
2. **先定调用方式**：确认实际请求是否为 STS 调用，不以工具名、模板是否声明 `ProtectedEnabled` 或资源创建成功推断。非 STS 调用进入普通授权与请求参数排查。
3. **核对保护状态**：以创建模板、部署记录或官方查询入口核对创建期 `ProtectedEnabled`。该属性默认 `false` 且创建后不可更新，不能把当前模板改成 `false` 当作原地解除保护；状态未知时保留未知。
4. **核对创建者**：STS 调用且保护为 `true` 时，核对调用者是否就是创建该终端节点的用户。未核对前不用权限策略猜测替代创建记录。
5. **分支后继续查**：命中保护条件时先调整执行身份或由创建者发起操作；未命中时继续按权限策略、请求参数、目标资源状态与错误原文排查，不在本页推断完整失败清单。

## 分支判断

| 证据组合 | 判断 | 下一步 |
| --- | --- | --- |
| 非 STS 调用被拒 | 不适用该开关 | 查普通授权、请求参数与具体错误。 |
| STS 调用、`ProtectedEnabled=true`、调用者不是创建者 | 命中托管保护 | 由创建终端节点的用户执行或调整执行身份；不改网络配置，不盲目重建。 |
| STS 调用、`ProtectedEnabled=true`、调用者是创建者 | 保护条件已满足 | 继续查普通授权、请求参数与具体错误。 |
| STS 调用、`ProtectedEnabled=false` 或未设置 | 未开启托管保护 | 继续查普通授权、请求参数与具体错误。 |
| 调用方式、保护状态或创建者身份未知 | 结论未定 | 先补证据；不因未知而改安全组、白名单或重建。 |

## 创建与变更决策

- 业务明确要求“只有创建者可通过 STS 修改或删除”时，才在创建时设置 `ProtectedEnabled: true`；需求未明确时不设置，保持默认 `false`。
- 多个运维身份都会通过 STS 修改或删除同一终端节点时，创建前先确认身份模型；开启后该额外身份条件不能通过原地更新移除。
- 既有终端节点确需调整该属性或更换创建者模型时，不能把它当作可原地修改项；是否替换终端节点须结合业务连续性、域名与客户端影响另行评估，可用区、交换机或指定私网 IP 的迁移路径见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。
- 操作权限被拒不是网络连通性故障。安全组管理数据通信，服务白名单与连接审批管理服务接入；命中托管保护时先处理调用身份，不改这些网络或服务接入配置。若操作成功后仍有连通性问题，再按对应专题排查。

## 依赖与核对入口

- 判断需要三类信息：调用方式（是否 STS）、终端节点创建时的 `ProtectedEnabled` 取值、创建该终端节点的用户。前两者优先从创建模板或部署记录核对；既有终端节点的当前保护状态与创建者身份如需查询，以官方[创建和管理终端节点](https://help.aliyun.com/zh/privatelink/create-and-manage-endpoints/)与所用调用方式的官方 API 文档为查询入口，本页不推断官方资料未列出的查询字段。
- 未经分支判断不要重建：替换终端节点会带来 `EndpointId`、`EndpointDomain`、`ZoneDomains` 变化与客户端配置同步，替换规划与复核清单见[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)。

## 容易踩什么坑

- 用 STS 身份被拒后先查或先改安全组、白名单、连接状态，把权限拒绝误判为连通性问题。
- 把 `ProtectedEnabled` 当作可在既有终端节点上原地打开/关闭的修复项，反复提交同一更新。
- 未设置该属性时误以为默认开启托管保护，据此解释拒绝或直接重建。
- 非 STS 调用的拒绝也被归因于该开关。
- 创建时开启 `ProtectedEnabled` 却未安排创建者身份承接后续修改与删除，自动化或多人协作写操作被拒；创建取舍见[创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)。
- 未区分“调用者不是创建者”与“调用者授权不足”就盲目重建，引入域名与客户端配置变更。

## 来源

- [ALIYUN::PrivateLink::VpcEndpoint ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)、[英文版](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-privatelink-vpcendpoint)：`ProtectedEnabled` 为 Boolean、默认 `false`、允许更新＝否、STS 调用方式下生效、开启后仅创建终端节点的用户可通过 STS 修改或删除。
- [创建终端节点接入](knowledge://clouds/aliyun/products/privatelink/create-vpc-endpoint.md)：创建时该属性的取舍；[终端节点配置迁移](knowledge://clouds/aliyun/products/privatelink/migrate-vpc-endpoint.md)：不可更新字段与替换规划。
