# 查找并复用已有云企业网实例

本专题整理 `DATASOURCE::CEN::CenInstances` 与参数选择器在复用已有 CEN 实例时的适用差异、字段边界和常见误配。

## 何时采用

- 模板职责是在既有 CEN 上追加转发路由器、连接、流日志等资源，或需要由调用方按环境选择实例时，应复用已有 CEN；不要为了拿到 `CenId` 而重复声明 `ALIYUN::CEN::CenInstance`，否则同栈可能意外创建第二张企业网。只有需要把实例生命周期纳入本栈时才新建，见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)。
- 需要在 ROS 栈内查询 CEN 实例清单，并把结果暴露给其他资源或 `Outputs` 时，使用 `DATASOURCE::CEN::CenInstances`；它是查询资源，不创建 CEN，也不改变已有 CEN 配置。
- 只需要让用户在部署时选择一个已有 CEN 实例 ID 时，使用无默认值 `String` 参数，按需配合 `AssociationProperty` 选择器；选择器与引用规则见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)。
- 需要新建网络或改变转发拓扑时，不要用数据源替代创建资源；按[接入 VPC 到企业版转发路由器](knowledge://clouds/aliyun/products/cen/transit-router-vpc-attachment.md)声明或引用对应对象。
- 数据源与选择器可以并存，但用途不同：选择器服务于用户选择单个 ID；数据源服务于栈内查询与结果输出。

## 用数据源查询实例

- `Properties.Filter`（list，可选）：查询过滤条件，用于收敛候选实例。列表项结构、可用过滤键、取值形式与多值关系以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances#concept-39276d7)为准，不能从字段名推断校验白名单。若用 `Json` 参数承载 `Filter`，参数值必须是官方列表结构，不能把普通字符串或对象当作列表。
- `Properties.RefreshOptions`（string，可选）：更新栈时数据源的刷新策略，摘录可见取值为 `Always`、`Never`；完整语义与默认值以官方资源定义为准。
- 可用输出属性（`Fn::GetAtt`）：`CenIds` 与 `Cens`。`CenIds` 是实例 ID 列表，适合获取 ID 清单；`Cens` 是实例详情列表，内部字段与状态枚举以官方数据源定义为准。下游引用应与输出的实际结构匹配，不要把列表输出当作单个 CEN ID 使用。
- 引用数据源输出同样只取官方声明属性；用输出 ID 可绑定 `ALIYUN::CEN::TransitRouter` 的 `CenId`、`ALIYUN::CEN::Flowlog` 的 `CenId` 等资源属性。
- 过滤结果可能包含多条记录时，下游引用前确认选择结果是否唯一；先精确收敛候选，再核对实例详情与目标环境是否一致。账号范围、跨账号授权与资源组过滤条件需按官方资源定义与产品文档确认。

局部引用片段（占位符，仅示意 `Filter` 的引用位置）：

```json
{
  "Type": "DATASOURCE::CEN::CenInstances",
  "Properties": {
    "Filter": { "Ref": "<Filter 参数逻辑 ID>" }
  }
}
```

## 易错边界

- 数据源查询结果为空或过滤过宽会导致下游引用失效；`Filter` 为空或未设置不代表查询范围已被确认，具体默认范围以官方数据源定义和账号权限为准。
- `CenIds` 是 ID 字符串列表，`Cens` 是详情对象列表；输出和下游引用时不要混用两种结果。
- 复用已有 CEN 不等于复用其全部子对象；转发路由器、连接、路由表仍需逐个定位、引用或创建。
- 多环境复用同一模板时，应把实例选择作为输入并让下游资源统一引用同一来源，避免同一环境混用数据源查询结果和手填 ID；既声明新 CEN 实例又用数据源选择旧实例会造成语义冲突。
- 数据源查询成功只说明 ROS 查询资源完成，不代表 CEN 网络配置、路由、带宽、权限、费用或运行健康已通过验证。

## 官方来源

- `DATASOURCE::CEN::CenInstances`：[官方 ROS 数据源说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances#concept-39276d7)
- `ALIYUN::CEN::CenInstance`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb)
- `ALIYUN::CEN::Flowlog`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog)
