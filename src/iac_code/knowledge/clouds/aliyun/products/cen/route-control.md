# 规划互通、隔离与引流

返回产品入口：[云企业网 CEN](knowledge://clouds/aliyun/products/cen/cen.md)。

本页说明企业版转发路由器的路由表、关联转发、路由传播与静态路由条目如何组合，用于设计互通域、隔离域和定向引流。

## 能力与语义区别

- **关联转发**决定从某个连接进入转发路由器的流量在哪张路由表查找下一跳（入向查表）。
- **路由传播**决定某张路由表学习哪些连接的路由（路由来源）。
- 两者可以分别指向不同的路由表，因此「连接关联表 A、向表 B 传播」是合法设计；把它们当成同一个开关会得出错误的隔离结论。
- 系统路由表随转发路由器自动创建，自定义路由表另行声明，二者是不同对象，ID 不能混用。

## 资源与连线

- [`ALIYUN::CEN::TransitRouterRouteTable`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetable#concept-e28048e)：`Properties.TransitRouterId` 必填，归属某个转发路由器；名称与描述可选（`TransitRouterRouteTableName`、`TransitRouterRouteTableDescription`）；输出 `TransitRouterRouteTableId`。
- [`ALIYUN::CEN::TransitRouterRouteTableAssociation`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetableassociation#concept-b32f2bd) 与 [`ALIYUN::CEN::TransitRouterRouteTablePropagation`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetablepropagation#concept-46df033)：都接受 `Properties.TransitRouterAttachmentId` 与 `Properties.TransitRouterRouteTableId`，输出回显这两个 ID 以及 `ResourceId`、`ResourceType`。连接 ID 来自 VPC 连接的 `TransitRouterAttachmentId` 输出，用 `Fn::GetAtt` 获取；路由表 ID 来自自定义表资源或转发路由器的系统表输出。
- [`ALIYUN::CEN::TransitRouterRouteEntry`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterrouteentry#concept-94f51e4)：`Properties.TransitRouterRouteTableId` 指向系统表或自定义表，目的前缀写 `Properties.TransitRouterRouteEntryDestinationCidrBlock`；经 VPC 连接转发时 `Properties.TransitRouterRouteEntryNextHopType` 取 `Attachment`，`Properties.TransitRouterRouteEntryNextHopId` 填该连接的 attachment ID；黑洞路由的下一跳类型为 `BlackHole`，无需填写下一跳 ID。输出 `TransitRouterRouteEntryId`。

## 操作决策

- **默认互通**：只依赖 VPC 连接上的默认关联与传播开关，不声明自定义表，适合全互通场景。
- **分域隔离**：为每个互通域建自定义表，只让同域连接相互关联与传播；此时按场景关闭连接上不应生效的默认开关，避免流量意外落回系统表。开关语义见[打通地域内 VPC 互通](knowledge://clouds/aliyun/products/cen/transit-router-networking.md)。
- **定向引流**：在指定路由表写静态条目，把目的前缀指向承担转发或检测的连接；需要丢弃某段流量时用 `BlackHole` 条目。
- **只读排查**：先按[复用已有网络资源与查询 CEN 实例](knowledge://clouds/aliyun/products/cen/reuse-and-query.md)确认目标 CEN 实例归属，再核对路由表关联关系；需要流量证据时开启[流日志](knowledge://clouds/aliyun/products/cen/flow-log.md)。

## 易错边界

- 静态条目不替代 VPC 路由表配置、回程路由或路由传播；只写单向条目常表现为「去程通、回程不通」。
- 路由表拓扑与开关取值属于场景选择，不能推广为产品全局限制；修改既有模板时不得删除既有的非目标路由或转发关系。
- 回程路由、真实可达性与配额需要部署后验证，离线核对不能证明。
