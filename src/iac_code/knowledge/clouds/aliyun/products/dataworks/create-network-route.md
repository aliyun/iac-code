# 创建 DataWorks 网络路由

资源定义见[`ALIYUN::DataWorks::Route`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)。

## 何时创建与选择网络来源

- 需要为 DataWorks 网络资源创建目的路由时，声明 `ALIYUN::DataWorks::Route`，并显式写 `Properties`；必填属性为 `DestinationCidr` 与 `NetworkId`。
- 复用已有网络资源时，由调用方提供网络资源 ID，用 `Type: Number` 参数或整数值传入 `NetworkId`，不要为了引用已有网络而新建网络资源。
- 网络资源需要同栈创建时，先查询该网络资源类型的官方 schema，确认可用输出和引用方式；只有确认输出是网络资源 ID 后，才用 `Ref` 或 `Fn::GetAtt` 建立隐式依赖。不要把工作空间 ID、路由 ID 或其他资源 ID 直接当作 `NetworkId`。
- 仅在存在真实顺序要求且隐式引用不足时使用 `DependsOn`，不要为无关资源添加依赖。

## 字段与更新

- `DestinationCidr` 是必填 string，表示基于目的地的路由 CIDR 地址块。官方资源定义未给出额外校验规则；具体 CIDR 取值以网络设计为准，不把摘录当作完整白名单。
- `NetworkId` 是必填 integer，表示路由所属网络资源 ID。JSON 中不要写成字符串；引用参数时参数 `Type` 应为 `Number`。官方 schema 标注该字段不可更新，创建前必须确认网络来源；需要变更网络归属时，按资源定义和产品流程处理，不要假设修改字段会安全迁移路由。
- `DwResourceGroupId` 是可选 string，表示路由所属 DataWorks 资源组。它与 Project 的 `ResourceGroupId` 字段名不同，不可互换；仅在业务要求资源组归属时写入。

## 输出与排错

可用 `Fn::GetAtt` 输出包括 `RouteId`、`ResourceId`、`CreateTime`、`DestinationCidr`、`NetworkId`、`DwResourceGroupId`。

- `RouteId` 是路由 ID；`ResourceId` 是路由所属网络资源的标识符。二者语义不同，不得互换。
- `NetworkId` 输出是路由所属网络资源 ID。输出前先确认下游需要的 ID 语义；不要用路由输出去引用网络资源本身，除非目标资源 schema 明确接受该输出。
- 官方 schema 标注 `DestinationCidr` 可更新、`NetworkId` 不可更新。排查变更失败时先区分字段更新能力，再核对当前值与网络资源状态。

## 条件创建与易错边界

- 按条件创建或跳过路由时，资源与读取其属性的输出使用同一条件，避免资源被跳过后输出仍尝试取属性；通用条件写法见[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- `ALIYUN::DataWorks::Route` 不是通用 VPC 路由表资源；创建普通网络路由时，先核对网络产品对应的 ROS 类型。
- 若网络资源类型不在本目录覆盖范围，必须查询其 schema 后再写引用；不能凭字段名或 API 参数推断 ROS 层级。

## 官方资料

- [`ALIYUN::DataWorks::Route` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)
