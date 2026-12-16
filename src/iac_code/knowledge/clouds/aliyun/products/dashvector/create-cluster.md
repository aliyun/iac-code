# 随栈创建 DashVector 集群

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。需要新集群、生命周期由当前栈管理，且名称、规格、副本数由模板参数统一管理时，在 `Resources` 中声明 `ALIYUN::DashVector::Cluster`。已有集群满足要求时优先复用，见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)；规格与副本数取舍见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)。

## 集群命名与同账号唯一性

- `ClusterName` 必填 string，官方 `AllowedPattern` 为 `^[-a-zA-Z0-9_]{3,32}$`：3–32 位，仅限英文字母、数字、下划线 `_` 与中划线 `-`；中文或其他符号非法。
- 同一账户中不允许两个同名 Cluster 同时存在；同名已有集群会触发唯一性检查报错（与 `IgnoreExisting` 的关系见复用专题）。
- 不要把 `ClusterName` 与运行时 Collection 名称混淆。
- 名称正则是资源属性约束，不自动成为参数级 `AllowedPattern`；参数化与取值限制边界见下文。

来源：[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)。

## 必填属性与结构核对

- 三个必填属性 `ClusterName`、`ClusterType`、`ReplicaCount` 均为 `Properties` 顶层标量，完整路径形如 `Properties.ClusterName`。创建时显式写入确定的名称、规格与副本数，不依赖服务默认值。
- 提供的官方 schema 未列出嵌套配置对象或列表项，也未列出 `VpcId`、`VSwitchId`、`ChargeType`、`EndpointType` 等字段。ROS 属性名以官方 ROS schema 为准，不得凭 DashVector OpenAPI/SDK 参数名推断或改写属性与层级；必需但未确认的字段先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)，无法确认则明确说明缺口。

最短局部片段（`<...>` 为占位符）：

```json
"<资源逻辑ID>": {
  "Type": "ALIYUN::DashVector::Cluster",
  "Properties": {
    "ClusterName": { "Ref": "<名称参数>" },
    "ClusterType": { "Ref": "<类型参数>" },
    "ReplicaCount": { "Ref": "<副本数参数>" }
  }
}
```

## 参数化与取值限制的边界

- 三个必填属性各自绑定独立输入，调用方明确指定的绑定优先；不要多个属性共用一个参数，也不要复用其他集群或资源的输入：`ClusterName` 同账户唯一，`ClusterType`/`ReplicaCount` 不允许更新，共用参数会让一次改值同时冲击多个集群的不可更新字段（迁移场景见[DashVector 迁移时的模板变更边界](knowledge://clouds/aliyun/products/dashvector/migration-template-changes.md)）。
- 资源属性约束（`ClusterName` 正则、`ClusterType` 枚举、`ReplicaCount` 1–5）是资源侧校验，不自动等于参数级 `AllowedPattern`/`AllowedValues`/`MinValue`/`MaxValue`；参数侧校验不替代资源属性约束。是否添加参数级取值限制取决于编排需求，不能把资源 schema 枚举当作必须写入参数的清单。
- 必填输入仍须无 `Default` 且创建资源栈时传值；`Required` 按[官方参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)仅影响控制台前端展示、不参与参数校验，不能替代传值。
- 无论参数侧是否校验，`ReplicaCount` 都须是 1–5 的整数，参数类型用 `Number`。

## 资源身份与输出引用核对

- `ClusterName` 是账户内实例名称属性，不是 ROS 逻辑 ID；`Cluster` 只是类型短名。不要因类型短名或 `Cluster*` 属性前缀误改资源身份，也不要把「取资源身份」误写成「取名称属性」。类型、属性与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)为准。
- `Fn::GetAtt` 目标必须是 `Resources` 中实际声明的 `ALIYUN::DashVector::Cluster` 逻辑 ID，属性名用官方输出 `InstanceId`、`Endpoint`、`ClusterName`。需要实例 ID 时取 `InstanceId`，不用 `ClusterName`、`Endpoint`、输入参数或资源级 `Ref` 替代；参数与伪参数不能作为被取属性的资源目标。
- 修改既有模板时沿用原资源身份与参数绑定，除非需求明确变更；改动逻辑 ID 后须同步所有指向它的属性 `Ref` 与下游 `Fn::GetAtt`，避免悬空或误指向同名属性。变更边界见[DashVector 迁移时的模板变更边界](knowledge://clouds/aliyun/products/dashvector/migration-template-changes.md)。

## 资源依赖

官方 schema 未声明本资源必须依赖其他 ROS 资源，可独立声明；`Properties` 对已声明参数的 `Ref` 只是参数引用，不是资源依赖。

## 字段不可更新

[官方 ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)将 `ClusterName`、`ClusterType`、`ReplicaCount`、`IgnoreExisting` 均标记为「允许更新：否」。变更规格或副本数时，不要假设 ROS 会原地完成变更；先评估新建集群与数据迁移，或调整部署方案。升配适用性、ROS 更新行为与迁移决策清单见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。

## 创建时易错边界

- `ClusterName` 含中文或非法符号、长度越界，或与同账户已有集群重名。
- 遗漏必填属性，或凭 SDK 字段名臆造嵌套结构、网络与计费属性。
- 假设规格、副本数可以随栈原地更新。
- 把类型短名 `Cluster` 或 `ClusterName` 参数误当本栈资源身份，导致 `Fn::GetAtt` 目标错位；或改动逻辑 ID 后未同步下游引用。
- 把资源属性约束自动抄成参数级校验，或用 `Required` 替代无默认值且创建时传值。
- 多个必填属性共用一个参数，或误用其他集群/资源的输入。
