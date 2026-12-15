# 已有资源与同栈新建选择

## 何时采用

- 已有 CEN、转发路由器、VPC、交换机或网络实例连接需要复用时，不在模板中重复声明资源，而是用无默认值参数或数据源引入其 ID；不要为绕过填写而写死物理 ID 或添加默认值。
- 需要随栈创建并管理生命周期时，才声明对应 CEN 资源；新建对象应先于下游资源声明，并通过引用建立依赖。
- 混合模式常见于 CEN 与转发路由器已由平台统一管理，模板只追加连接、路由表或流日志；此时每个引用都要指向正确层级的既有对象 ID。

## 依赖与引用

- `Ref` 指向已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::Region`）；指向已声明资源时返回其主 ID，例如 CEN 实例的 `CenId`、转发路由器的 `TransitRouterId`，可直接用于 `Outputs`。各类型 `Ref` 返回的主 ID 以官方资源定义为准。
- `Fn::GetAtt` 只用于已声明资源的官方输出属性；参数与伪参数不能作为被取属性的资源。需要 `CenId`、`TransitRouterAttachmentId`、`SystemTransitRouterRouteTableId`、`TransitRouterRouteTableId` 等输出时，先核对目标资源的官方输出列表。
- 两个引用函数的合法目标不同，不要混用。

## 参数选择器

- 让调用方在控制台选择已有资源时，参数可使用 ROS `AssociationProperty`；选择器名称与资源类型名不同，须分别核对，不能由一方推断另一方：

| 选择目标 | AssociationProperty |
| --- | --- |
| CEN 实例 | `ALIYUN::CEN::Instance::CenId` |
| 转发路由器 | `ALIYUN::CEN::TransitRouter::TransitRouterId` |
| VPC | `ALIYUN::ECS::VPC::VPCId` |
| 可用区 | `ALIYUN::ECS::ZoneId` |
| 交换机 | `ALIYUN::VPC::VSwitch::VSwitchId` |

- `AssociationPropertyMetadata` 可联动过滤候选值，例如按地域、VPC 与可用区限定交换机候选（占位符示例）：

```json
{
  "AssociationProperty": "ALIYUN::VPC::VSwitch::VSwitchId",
  "AssociationPropertyMetadata": {
    "RegionId": "${ALIYUN::Region}",
    "VpcId": "${<VPC参数名>}",
    "ZoneId": "${<可用区参数名>}"
  }
}
```

- 地域过滤可使用 ROS 伪参数（如 `${ALIYUN::Region}`）；`AssociationProperty` 与 `AssociationPropertyMetadata` 的完整取值和筛选字段以[官方说明](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)为准，不凭名称推断。

## 操作决策

- 复用已有 CEN：用 `DATASOURCE::CEN::CenInstances` 查询或用选择器参数获取 `CenId`，不要重复声明 CEN 实例；查询细节见[查找并复用已有云企业网实例](knowledge://clouds/aliyun/products/cen/lookup-cen-instances.md)。
- 同栈新建 CEN：声明 `ALIYUN::CEN::CenInstance`，下游用 `Ref` 或 `Fn::GetAtt` 取 `CenId`。
- 复用已有转发路由器：用参数选择 `TransitRouterId`；与 VPC 连接的绑定边界见[接入 VPC 到企业版转发路由器](knowledge://clouds/aliyun/products/cen/transit-router-vpc-attachment.md)。
- 同栈新建转发路由器：声明资源后引用其输出；需要系统路由表 ID 时使用 `SystemTransitRouterRouteTableId`。
- 复用 VPC、交换机或已有连接时，用对应参数或选择器引入 ID；同栈创建时先创建 VPC、交换机或连接，再由路由、流日志等下游资源引用。

## 易错边界

- 不要把不同资源的主 ID 或输出属性互相替代；CEN 实例、转发路由器、VPC、连接与路由表是不同对象。
- 可选能力按启用条件使用；未启用对应能力时不主动补齐可选默认值。
- 修改既有模板时，只按本次目标资源调整依赖，不得据此删除既有非目标资源。
- 选择器只是输入辅助；无默认值参数意味着部署时必须由调用方提供值。

## 官方依据

- `ALIYUN::CEN::CenInstance`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb)
- `ALIYUN::CEN::TransitRouter`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter#concept-ebe3f18)
- `DATASOURCE::CEN::CenInstances`：[官方 ROS 数据源说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances#concept-39276d7)
- `AssociationProperty` 与 `AssociationPropertyMetadata`：[官方说明](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)
