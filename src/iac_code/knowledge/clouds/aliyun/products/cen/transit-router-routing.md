# 编排转发路由器路由

## 何时采用

- 需要业务隔离（不同连接的入流量查不同表）、精确控制路由学习范围，或需要指定下一跳与黑洞路由时，在系统路由表之外创建自定义路由表并配置关联、传播与静态路由。
- 只需默认互通时，可依赖系统路由表与 VPC 连接上的默认开关，见[接入 VPC 到企业版转发路由器](knowledge://clouds/aliyun/products/cen/transit-router-vpc-attachment.md)。
- 跨地域连接的路由编排有额外条件与费用考量，需按对应官方文档核对，不能从单地域 VPC 场景类推。

## 依赖与对象关系

- 自定义路由表 `ALIYUN::CEN::TransitRouterRouteTable`：`Properties.TransitRouterId` 必填，归属转发路由器；可选 `TransitRouterRouteTableName`、`TransitRouterRouteTableDescription`；输出 `TransitRouterRouteTableId`。
- 系统路由表随 `ALIYUN::CEN::TransitRouter` 创建，ID 经输出 `SystemTransitRouterRouteTableId` 获取；与自定义表是不同对象。
- 关联转发 `ALIYUN::CEN::TransitRouterRouteTableAssociation` 与路由传播 `ALIYUN::CEN::TransitRouterRouteTablePropagation` 都使用 `Properties.TransitRouterAttachmentId` 与 `Properties.TransitRouterRouteTableId`，可分别指向不同路由表；输出包含 `TransitRouterRouteTableId`、`TransitRouterAttachmentId`、`ResourceId`、`ResourceType`。
- 静态路由条目 `ALIYUN::CEN::TransitRouterRouteEntry`：`Properties.TransitRouterRouteTableId` 指向系统或自定义表；输出 `TransitRouterRouteEntryId`。
- 路由对象引用同栈连接、路由表或转发路由器时，沿用[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)的 `Ref` / `Fn::GetAtt` 判断：`Ref` 取已声明资源主 ID，其他官方输出用 `Fn::GetAtt`。

## 操作决策

- 关联转发：决定从该连接进入的流量在哪张转发路由器路由表查找下一跳。
- 路由传播：决定目标路由表学习该连接的路由。
- 两者可分别配置至不同表；显式自定义转发关系时，按场景关闭 VPC 连接上不应生效的默认关联/传播开关（见[接入 VPC 到企业版转发路由器](knowledge://clouds/aliyun/products/cen/transit-router-vpc-attachment.md)）。
- 静态路由：目的前缀用 `Properties.TransitRouterRouteEntryDestinationCidrBlock`；经 VPC 连接转发时 `Properties.TransitRouterRouteEntryNextHopType` 取 `Attachment`，且 `Properties.TransitRouterRouteEntryNextHopId` 指向该连接的 attachment ID；黑洞路由的下一跳类型为 `BlackHole`，表示丢弃去往目标网段的流量，无需填写 `TransitRouterRouteEntryNextHopId`。
- 静态条目不替代 VPC 路由表配置、回程路由或路由传播；端到端可达性需结合两端网络实例路由与连接状态判断。

## 复用已有对象还是同栈创建

- 复用：转发路由器、连接与路由表已存在时，用参数或选择器承接 ID，不在模板中重复声明；规则见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)。
- 同栈创建：先声明转发路由器与连接，再声明路由表、关联/传播或静态路由，下游引用其官方输出（如 `TransitRouterAttachmentId`、`TransitRouterRouteTableId`）建立依赖，避免手填物理 ID。

## 易错边界

- 关联/传播资源连线必须使用连接（attachment）ID 与路由表 ID，不能用 VPC ID 代替，也不能用转发路由器 ID 代替路由表 ID。
- 关联与传播方向不同，容易写反：关联影响查表，传播影响路由学习。
- 不要为消除配置错误而强制删除已有路由或转发关系，应先核对对象与引用是否正确；修改边界见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)。
- 名称字段 `TransitRouterRouteTableName` 只属于路由表资源，不要与其他 CEN 资源名称混用。
- 可用区支持、网段冲突、回程路由、配额、权限、费用与最终流量可达性属于部署前后的验证项，离线文档不能替代。

## 官方来源

- `ALIYUN::CEN::TransitRouterRouteTable`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetable#concept-e28048e)
- `ALIYUN::CEN::TransitRouterRouteTableAssociation`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetableassociation#concept-b32f2bd)
- `ALIYUN::CEN::TransitRouterRouteTablePropagation`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetablepropagation#concept-46df033)
- `ALIYUN::CEN::TransitRouterRouteEntry`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterrouteentry#concept-94f51e4)
