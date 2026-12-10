# 接入 VPC 到企业版转发路由器

本专题整理同账号、单地域企业版 CEN 中 CEN 实例、转发路由器与 VPC 连接的采用时机、依赖、字段边界与常见误配；跨账号、跨地域、VBR、VPN、ECR 等场景需另查对应官方文档，不能从本页 VPC 互通结论类推。

## 何时采用

- 需要多个 VPC 或 VPC 与本地数据中心通过一张高可用私网通信，并由转发路由器统一查表时，先创建或复用 CEN 实例，再在目标地域用企业版转发路由器接入 VPC，而不是在 VPC 之间复制点对点连接。
- 需要同地域内按业务划分互通与隔离，或为路由编排准备对象时，同样先建立 CEN 实例、转发路由器与 VPC 连接这条接入链路；路由表与转发关系另见[编排转发路由器路由](knowledge://clouds/aliyun/products/cen/transit-router-routing.md)。
- 单地域普通场景：转发路由器随 ROS 栈所在地域创建，不需要显式设置地域属性。

## 依赖与对象关系

- 接入链路：CEN 实例 ← 转发路由器（`CenId` 绑定）← VPC 连接（`TransitRouterId` + `VpcId` + `ZoneMappings`）。
- 常用资源与输出（属性均位于 `Properties` 下）：

| 资源类型 | 关键属性 | 可用输出（`Fn::GetAtt`） |
| --- | --- | --- |
| `ALIYUN::CEN::CenInstance` | 可选 `Name` | `CenId`、`Arn` |
| `ALIYUN::CEN::TransitRouter` | 必填 `CenId`；可选 `TransitRouterName`、`TransitRouterDescription` | `TransitRouterId`、`SystemTransitRouterRouteTableId` |
| `ALIYUN::CEN::TransitRouterVpcAttachment` | `TransitRouterId`、`VpcId`、必填 `ZoneMappings`；可选 `TransitRouterAttachmentName` | `TransitRouterAttachmentId` |

- `SystemTransitRouterRouteTableId` 指向随转发路由器创建的系统路由表，与自定义路由表是不同对象。
- 各资源名称字段不同（`Name`、`TransitRouterName`、`TransitRouterAttachmentName`），不要跨资源混用；长度与字符约束以对应官方资源定义为准。
- `ALIYUN::CEN::CenInstanceAttachment` 与企业版 VPC 连接的 ROS 属性和适用场景不同，不要混用；其字段需另查官方 schema。

## ZoneMappings 配置

- `ZoneMappings` 是 `Properties` 下的列表，列表项为配置对象，完整路径 `Properties.ZoneMappings[*].ZoneId` 与 `Properties.ZoneMappings[*].VSwitchId`；交换机必须属于目标 VPC 且位于对应可用区，可用区须受企业版转发路由器支持。
- 最短局部示例（占位符，项数与顺序按场景和用户要求确定）：

```json
{
  "ZoneMappings": [
    { "ZoneId": { "Ref": "<可用区参数1>" }, "VSwitchId": { "Ref": "<交换机参数1>" } }
  ]
}
```

- 场景要求多可用区时，各映射使用目标 VPC 在不同支持可用区内的交换机；「两个不同可用区」只是常见场景要求，不能推广为所有地域和可用区拓扑的全局限制。用户指定映射顺序时，按指定顺序排列列表项。可用区是否支持企业版转发路由器、交换机是否满足接入要求属于部署前检查，离线校验不能证明。

## VPC 连接上的路由开关

以下均为 `ALIYUN::CEN::TransitRouterVpcAttachment` 的 `Properties` 布尔属性（JSON 中用 `true` 或 `false` 表示），方向和作用不同：

- `RouteTableAssociationEnabled`：连接是否关联默认转发路由器路由表，影响入流量查表。
- `RouteTablePropagationEnabled`：连接是否向默认路由表传播（学习）路由。
- `AutoCreateVpcRoute`：VPC 侧是否自动创建路由条目。
- `AutoPublishRouteEnabled`：企业版转发路由器是否自动发布路由到 VPC 实例，勿与转发路由器路由表的路由学习混同。

显式创建自定义转发关系（见[编排转发路由器路由](knowledge://clouds/aliyun/products/cen/transit-router-routing.md)）时，应按场景关闭不应生效的默认关联/传播开关；开关取值以场景要求为准，不是产品固定值，默认值查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment#concept-bd3b903)。

## 复用已有对象还是同栈创建

- 复用已有 CEN、转发路由器、VPC、交换机或可用区时，不在模板中重复声明，用无默认值参数或数据源引入 ID；选择器与引用规则见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)，查询 CEN 实例见[查找并复用已有云企业网实例](knowledge://clouds/aliyun/products/cen/lookup-cen-instances.md)。
- 同栈创建时先声明上游对象，下游用 `Ref`（主 ID）或 `Fn::GetAtt`（其他官方输出）建立依赖，避免手填物理 ID。
- 混合模式常见于 CEN 与转发路由器已由平台统一管理，模板只追加连接、路由或流日志；此时每个引用都要指向正确层级的既有对象 ID。
- 显式选择现有或同栈转发路由器时，VPC 连接不需要再无条件添加 `CenId`。

## 易错边界

- 交换机不属于目标 VPC、可用区不匹配或不受企业版转发路由器支持，是 VPC 连接创建失败的常见原因。
- CEN 实例 ID、转发路由器 ID、VPC ID 与连接 ID 不可互相替代。
- 模板离线校验只能核对声明结构与引用，不代表已验证库存、可用区能力、网段冲突、权限、配额、费用、回程路由或流量可达性。

## 官方来源

- `ALIYUN::CEN::CenInstance`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb)
- `ALIYUN::CEN::TransitRouter`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter#concept-ebe3f18)
- `ALIYUN::CEN::TransitRouterVpcAttachment`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment#concept-bd3b903)
