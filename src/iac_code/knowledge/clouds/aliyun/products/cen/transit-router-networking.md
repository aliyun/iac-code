# 打通地域内 VPC 互通

返回产品入口：[云企业网 CEN](knowledge://clouds/aliyun/products/cen/cen.md)。

本页覆盖同账号、单地域企业版转发路由器拓扑：CEN 实例、转发路由器、VPC 连接的对象关系、接入规划与路由开关取舍。

## 能力与对象关系

接入链路是 CEN 实例 ← 转发路由器（`CenId` 绑定）← VPC 连接（`TransitRouterId` + `VpcId` + `ZoneMappings`）。转发路由器创建时自带系统路由表，其 ID 由 `SystemTransitRouterRouteTableId` 输出，与后续自定义路由表是不同对象。

- [`ALIYUN::CEN::CenInstance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb)：承载网络，名称为可选 `Properties.Name`，输出 `CenId` 与 `Arn`。
- [`ALIYUN::CEN::TransitRouter`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter#concept-ebe3f18)：`Properties.CenId` 必填，同栈新建时用 `Ref` 指向已声明的 CEN 资源；名称与描述可选。单地域场景随当前 ROS 栈地域创建，不需要显式地域属性。输出 `TransitRouterId` 与 `SystemTransitRouterRouteTableId`。
- [`ALIYUN::CEN::TransitRouterVpcAttachment`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment#concept-bd3b903)：`Properties.TransitRouterId` 选定现有或同栈转发路由器，`Properties.VpcId` 选定目标 VPC，`Properties.ZoneMappings` 必填，连接名称可选；输出 `TransitRouterAttachmentId`，它是后续路由关联、传播、静态路由和流日志的连线依据。

## 操作决策

**复用还是新建转发路由器**：同栈新建时声明 `ALIYUN::CEN::TransitRouter` 并用 `Ref` 绑定 CEN 实例；复用已有转发路由器时不再声明该资源，参数与连线判断见[复用已有网络资源与查询 CEN 实例](knowledge://clouds/aliyun/products/cen/reuse-and-query.md)。

**接入可用区规划**：`ZoneMappings` 是 `Properties` 下的列表，列表项为配置对象，完整路径为 `Properties.ZoneMappings[*].ZoneId` 与 `Properties.ZoneMappings[*].VSwitchId`，逐项核对交换机与可用区的对应关系。场景要求多可用区冗余时，使用目标 VPC 在不同受支持可用区内的交换机；「两个不同可用区」只是常见场景要求，映射数量与可用区选择按场景和地域支持情况确定，用户指定顺序时按指定顺序排列。

最短局部片段（占位符，项数与顺序按场景确定）：

```json
{
  "ZoneMappings": [
    { "ZoneId": { "Ref": "<可用区参数1>" }, "VSwitchId": { "Ref": "<交换机参数1>" } },
    { "ZoneId": { "Ref": "<可用区参数2>" }, "VSwitchId": { "Ref": "<交换机参数2>" } }
  ]
}
```

**VPC 连接上的路由开关**：四个开关都是 `ALIYUN::CEN::TransitRouterVpcAttachment` 的 `Properties` 布尔属性，在 JSON 中写 `true` 或 `false`，默认值查目标 ROS schema。`RouteTableAssociationEnabled` 控制连接是否关联默认转发路由器路由表，`RouteTablePropagationEnabled` 控制连接是否向默认表传播路由；`AutoCreateVpcRoute` 是 VPC 侧自动添加路由，`AutoPublishRouteEnabled` 是向 VPC 宣告路由，方向不同，不要与转发路由器路由表的路由学习混同。显式创建自定义关联或传播资源时，应按场景关闭不应生效的默认关联/传播开关；开关取值以需求为准，不是产品固定值。自定义表与静态路由的规划见[规划互通、隔离与引流](knowledge://clouds/aliyun/products/cen/route-control.md)。

## 易错边界

- 各资源名称字段不同（`Name`、`TransitRouterName`、`TransitRouterAttachmentName`、`TransitRouterRouteTableName`），不要跨资源混用。
- `ALIYUN::CEN::CenInstanceAttachment` 与企业版 VPC 连接的属性和适用场景不同，字段需另查官方 schema，不要互相替代。
- 可用区是否支持企业版转发路由器、交换机是否满足接入要求属于部署前检查项，离线核对不能证明。
- 不要为消除配置错误而强制删除已有路由或转发关系；产品约束只适用于本次涉及的资源。
