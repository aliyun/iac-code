# 随栈创建 DashVector 集群

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。需要新集群、生命周期由当前栈管理，且名称、规格、副本数由模板参数统一管理时，在 `Resources` 中声明 `ALIYUN::DashVector::Cluster`。已有集群满足要求时优先复用，见[复用已有集群与引用边界](knowledge://clouds/aliyun/products/dashvector/reuse-cluster.md)；规格与副本数取舍见[集群选型与规格](knowledge://clouds/aliyun/products/dashvector/cluster-sizing.md)。

## 集群命名与同账号唯一性

- `ClusterName` 必填 string，官方 `AllowedPattern` 为 `^[-a-zA-Z0-9_]{3,32}$`：3–32 位，仅限英文字母、数字、下划线 `_` 与中划线 `-`；中文或其他符号非法。
- 同一账户中不允许两个同名 Cluster 同时存在；同名已有集群会触发唯一性检查报错（与 `IgnoreExisting` 的关系见复用专题）。
- 不要把 `ClusterName` 与运行时 Collection 名称混淆。
- 参数化时名称参数可设置与资源约束一致的 `AllowedPattern`/`MinLength`/`MaxLength` 做前置校验，不替代资源属性约束。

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

## 资源依赖与部署结构

- 官方 schema 未声明本资源必须依赖其他 ROS 资源，可独立声明；典型模板中的依赖只是 `Properties` 对已声明参数的 `Ref` 引用。
- 典型部署结构：`Parameters` 声明名称与规格参数（`String`）、副本数参数（`Number`）→ `Resources` 声明本资源，三个必填属性分别 `Ref` 对应参数 → `Outputs` 通过 `Fn::GetAtt` 输出 `InstanceId`（也可按需输出 `ClusterName`、`Endpoint`，引用边界见复用专题）。

## 字段不可更新

官方 ROS 资源文档将 `ClusterName`、`ClusterType`、`ReplicaCount`、`IgnoreExisting` 均标记为「允许更新：否」。变更规格或副本数时，不要假设 ROS 会原地完成变更；先评估新建集群与数据迁移，或调整部署方案。升配适用性、ROS 更新行为与迁移决策清单见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。

## 创建时易错边界

- `ClusterName` 含中文或非法符号、长度越界，或与同账户已有集群重名。
- 遗漏必填属性，或凭 SDK 字段名臆造嵌套结构、网络与计费属性。
- 假设规格、副本数可以随栈原地更新。

## 官方来源

- [ALIYUN::DashVector::Cluster ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)
