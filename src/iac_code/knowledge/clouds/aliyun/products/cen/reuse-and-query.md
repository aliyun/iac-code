# 复用已有网络资源与查询 CEN 实例

返回产品入口：[云企业网 CEN](knowledge://clouds/aliyun/products/cen/cen.md)。

本页区分三种做法：复用账号内已有对象、同栈新建对象、只读查询对象清单，并给出选择器与数据源资源的配置判断。

## 操作决策

- **复用已有资源**（CEN 实例、转发路由器、VPC、交换机、可用区等）：不在模板中重复声明这些资源，用无默认值的 `String` 参数供调用方选择，资源属性中以 `Ref` 引用该参数；不要写死实例 ID，也不要补默认值。
- **同栈新建资源**：声明资源后用 `Ref` 引用其逻辑 ID 建立依赖。`Ref` 指向已声明资源时返回主资源 ID（CEN 实例为 `CenId`，转发路由器为 `TransitRouterId`，与各自主要输出一致，具体以官方 schema 为准），可直接用于 `Outputs`；需要其他声明输出属性时改用 `Fn::GetAtt`。
- **只读查询**：需要账号内 CEN 实例清单时用 [`DATASOURCE::CEN::CenInstances`](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances#concept-39276d7)，它不创建任何网络对象，也不改变既有拓扑；查不到实例不会新建。

## 参数选择器与联动过滤

选择器名称与 ROS 资源类型名不同，须分别核对，不能由一方推断另一方：CEN 实例用 `ALIYUN::CEN::Instance::CenId`，转发路由器用 `ALIYUN::CEN::TransitRouter::TransitRouterId`，VPC 用 `ALIYUN::ECS::VPC::VPCId`，可用区用 `ALIYUN::ECS::ZoneId`，交换机用 `ALIYUN::VPC::VSwitch::VSwitchId`。

`AssociationPropertyMetadata` 可联动过滤候选值，例如按地域、VPC 与可用区限定交换机候选；地域可用 ROS 伪参数（如 `${ALIYUN::Region}`）。最短局部片段（占位符）：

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

参数分组、标签等展示元数据写法见[模板参数](knowledge://clouds/aliyun/products/ros/template-parameters.md)；它们属于参数定义内的展示信息，与资源 `Properties` 的按需填写是两回事。

## 查询 CEN 实例的配置判断

- `Properties.Filter` 是可选的过滤条件列表，列表项形如 `{"Key": ..., "Value": [...]}`：`Key` 必填，合法值为 `CenId`、`Name`，按其他字段过滤须另查官方 schema，不得臆造字段；`Value` 为可选的过滤值列表，同一 `Key` 的多个取值之间为或关系，命中其一即视为匹配，不是「与」。条件由调用方决定时，用 `Json` 类型参数承载并以 `Ref` 引用，避免把实例 ID 或名称固化进模板；含敏感取值时可按需设置参数的 `NoEcho`。不要凭 API 参数名推断 ROS 层级。
- `Properties.RefreshOptions` 控制栈更新时是否刷新数据源，取值 `Always` 或 `Never`（`Never` 表示更新栈时不刷新该数据源）。查询结果是栈执行时的快照，实例后续变化不会自动反映；需要每次更新都拿到最新实例清单时选 `Always`；默认值查官方 schema。
- 输出属性为 `CenIds`（实例 ID 列表）与 `Cens`（实例详情列表，含 `CenId`、`Name`、`Status`、`Description`、`CreationTime`、`Ipv6Level`、`ProtectionLevel`（网段重叠级别）、`ResourceGroupId`、`CenBandwidthPackageIds`、`Tags`）。`Status` 取值 `Creating`/`Active`/`Deleting`，`Active` 才是运行中。在 `Outputs` 中用 `{"Fn::GetAtt": ["<数据源逻辑 ID>", "CenIds"]}` 取 ID 列表，需要实例详情时改取 `Cens`。
- `CenIds` 与 `Cens` 都是列表，不能把 `CenIds` 整体当作单个 `CenId` 传给下游资源（如 `ALIYUN::CEN::TransitRouter`、`ALIYUN::CEN::Flowlog` 的 `CenId`）；从列表取单个元素需配合 ROS 内置函数，写法以官方示例为准。
- 数据源资源与其输出可以按同一条件启用：只在需要查询的环境分支声明查询，并让引用它的输出使用相同条件，避免输出引用未创建的资源。条件表达式与参数写法见[模板参数](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 易错边界

- 查询结果为空不等于账号内没有 CEN 实例，先核对过滤条件与地域，再判断权限。
- 查询得到的实例 ID 用于其他资源前，确认账号与地域一致；跨账号、跨地域场景不能套用单地域结论。
- 复用已有转发路由器时只连 `TransitRouterId`，不要额外补一个无条件的 `CenId`；对象关系见[打通地域内 VPC 互通](knowledge://clouds/aliyun/products/cen/transit-router-networking.md)。
