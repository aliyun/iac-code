# EDAS 自定义地域查询与环境选择

本页覆盖 `DATASOURCE::EDAS::UserDefineRegions` 的适用场景、前提、输入与输出，以及与集群、部署分组、泳道组资源的衔接。

## 何时使用

EDAS 的自定义命名空间在物理地域内划分逻辑区域，标识格式 `物理地域:自定义命名空间标识`（与 `ALIYUN::EDAS::Cluster`、`ALIYUN::EDAS::SwimmingLaneGroup` 的 `LogicalRegionId` 口径一致）。当同一物理地域内需要区分多套环境或隔离单元，模板需要回传既有自定义地域清单、或在选择环境前确认可用命名空间时，用本数据源查询。它只查询不创建：自定义命名空间须已存在，创建入口见 [EDAS 官方文档](https://help.aliyun.com/zh/edas/)。需要新的隔离单元时，先经 EDAS 在目标物理地域内创建自定义命名空间，再由模板按环境查询并回传标识。

## 前提与输入约束

- 数据源资源，无创建动作；离线校验只能核对结构与引用，不能验证命名空间是否存在或查询是否成功。
- 离线摘要仅确认 `RefreshOptions`（string，可选）：堆栈更新时数据源的刷新策略，AllowedValues `Always`、`Never`；`Never` 的官方描述为更新时不刷新数据源（来源摘录不完整，完整语义与默认值以官方 schema 为准）。其他过滤属性未确认，使用前查官方资源定义，不得凭字段名推断。刷新策略经调用方提供的 `String` 参数传入时，在参数上声明与 schema 相同的 `AllowedValues`（`Always`、`Never`），把取值约束落实为参数级输入校验；仅在参数 `Description` 中写明取值不构成输入约束。
- 环境条件：仅在某一环境下查询时，用调用方提供的选择参数配合顶层 `Conditions` 控制本资源。`Conditions` 位于模板顶层，与 `Parameters`、`Resources`、`Outputs` 同级；常见写法为 `Fn::Equals`，第一操作数是选择参数引用、第二是待比较的环境值。`Condition` 只写一个已在 `Conditions` 中声明的条件名，不写表达式或条件名数组；需要组合条件时先在 `Conditions` 中定义再引用。未被任何资源或输出引用的条件不产生资源。
- 条件传播：引用本数据源输出的输出项须声明与资源相同的条件，否则条件为假时输出会引用不存在的资源。条件只决定是否查询与回传，不放宽取值约束；选择参数的候选取值可用 `AllowedValues` 约束，它是参数级输入白名单，不代替 `Conditions`。通用条件写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 输出

- 可用输出属性（`Fn::GetAtt`）：`Ids`（自定义地域 ID 列表）、`UserDefineRegions`（自定义地域详情列表）；不得获取未列出的属性。
- `UserDefineRegions` 列表项子字段未被离线摘要展开，引用内部字段前查官方文档确认完整属性路径。
- `Ids` 元素是否已是 `物理地域:标识` 格式的完整命名空间 ID，摘要未说明；跨资源回填前以官方文档核实，不得假定可直接充当 `LogicalRegionId`。

## 最小可检查片段

仅给出参数、条件、资源与输出四个局部片段（非完整模板；尖括号占位符按用户指定命名逐字替换）：

```json
"<刷新策略参数>": {
  "Type": "String",
  "AllowedValues": ["Always", "Never"]
}
```

```json
"<环境条件名>": { "Fn::Equals": [{ "Ref": "<环境选择参数>" }, "<环境值>"] }
```

```json
"<查询逻辑ID>": {
  "Type": "DATASOURCE::EDAS::UserDefineRegions",
  "Condition": "<环境条件名>",
  "Properties": {
    "RefreshOptions": { "Ref": "<刷新策略参数>" }
  }
}
```

```json
"<输出名>": {
  "Condition": "<环境条件名>",
  "Value": { "Fn::GetAtt": ["<查询逻辑ID>", "Ids"] }
}
```

核对点：条件片段位于顶层 `Conditions` 内，`<环境选择参数>` 为已声明的 `String` 参数，`<环境值>` 为其候选取值之一；`<刷新策略参数>` 为已声明的 `String` 参数，位于顶层 `Parameters` 内，其 `AllowedValues` 限 `Always`/`Never` 且与资源 schema 一致；资源的 `Condition` 与 `Type`、`Properties` 同级，输出的 `Condition` 与 `Value` 同级，均为同一已声明条件名；`Ids` 在该资源输出属性列表内。不需要条件控制时省略条件片段与资源、输出上的两处 `Condition`。片段仅用于离线校验，不代表命名空间存在或权限已验证。

## 与其他资源的衔接

- 查询结果服务于命名空间选择：`Cluster.LogicalRegionId`（可选）把集群落入既有自定义命名空间；`SwimmingLaneGroup.LogicalRegionId`（必填）指定泳道组所在命名空间；`DATASOURCE::EDAS::Clusters` 可按命名空间 ID 过滤集群。见[集群创建、查询与 ECS 导入](knowledge://clouds/aliyun/products/edas/cluster-and-members.md)与[部署分组与泳道组](knowledge://clouds/aliyun/products/edas/deploy-groups-and-swimlanes.md)。
- 部署分组（`ALIYUN::EDAS::DeployGroup`）经 `AppId` 关联已有应用；离线摘要未给出其对命名空间或集群的直接引用字段，本数据源的查询结果不直接填入部署分组属性，应用与命名空间的归属关系按官方文档核实。
- 本资源不创建命名空间、集群或应用；与其他资源无引用关系但需要先后顺序时，用 `DependsOn` 显式声明。

## 官方来源

- [DATASOURCE::EDAS::UserDefineRegions](https://help.aliyun.com/zh/ros/developer-reference/datasource-edas-userdefineregions#concept-0e3070f)
- [EDAS 产品文档](https://help.aliyun.com/zh/edas/)

字段依据上述官方文档的离线 GetResourceType 属性摘要核对；未覆盖字段以编写时查询的官方 schema 为准。
