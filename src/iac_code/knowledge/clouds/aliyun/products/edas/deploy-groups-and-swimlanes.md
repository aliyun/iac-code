# EDAS 部署分组与泳道组

本页覆盖 `ALIYUN::EDAS::DeployGroup` 与 `ALIYUN::EDAS::SwimmingLaneGroup` 的选型、约束与易错边界；属性均位于 `Resources.<逻辑ID>.Properties` 下，输出经 `Fn::GetAtt` 获取。

## 部署分组：ALIYUN::EDAS::DeployGroup

在 `AppId` 指定的已有 EDAS 应用下创建一个部署分组；不创建应用，应用 ID 由调用方提供。

- 必填：`AppId`（string，应用标识，不是集群 ID）、`GroupName`（string，长度 `{"Length": {"Max": 64, "Min": 1}}`，即 1～64 个字符，空串或超长会被拒绝）；均用 `String` 参数，不要用 `Number` 参数或数字字面量传值。
- 可用输出仅限：`AppId`、`GroupName`、`Id`；`Id` 为新建部署分组标识，`AppId` 为所属应用 ID，不得互换或自造名称（如 `DeployGroupId`）。
- 摘要未提供部署分组的集群引用字段，也未列出 EDAS 应用资源类型；不得凭字段名推断部署分组与集群的属性依赖，应用 ID 来源与跨资源引用的输出属性名须按目标资源官方 schema 核实。
- 最小片段（占位符按用户指定命名替换）：

```json
"Properties": {
  "AppId": { "Ref": "<应用IDString参数>" },
  "GroupName": { "Ref": "<分组名称String参数>" }
}
```

## 泳道组：ALIYUN::EDAS::SwimmingLaneGroup

在 `LogicalRegionId` 指定的已有自定义命名空间下创建泳道组，把 `AppIds` 列表中的已有应用纳入同一泳道组，`EntryApp` 指定入口应用；不创建应用，也不创建命名空间。

- 必填：`AppIds`（list，应用 ID 列表，用 `Json` 参数承载 JSON 数组，不要用 `String` 参数或逗号拼接字符串代替）、`EntryApp`（string，官方格式 `EDAS:{应用 ID}`，不是裸应用 ID）、`LogicalRegionId`（string，本资源中必填，格式 `物理地域:自定义命名空间标识`）、`Name`（string，最长 64 个字符）。
- 可用输出仅 `GroupId`（新建泳道组 ID）；不得自造名称（如 `SwimmingLaneGroupId`、`Id`）；`GroupId` 与部署分组输出 `Id` 是不同资源的不同属性。
- 摘要未给出 `AppIds` 的最小/最大长度与 `Name` 的字符集；入口应用是否必须包含在 `AppIds` 中，以及泳道规则、流量路由等配置均未确认，需要时查官方 schema。
- 命名空间清单可用 `DATASOURCE::EDAS::UserDefineRegions` 查询，见[自定义地域查询与环境选择](knowledge://clouds/aliyun/products/edas/userdefine-regions.md)。
- 最小片段（占位符按用户指定命名替换）：

```json
"Properties": {
  "AppIds": { "Ref": "<应用列表Json参数>" },
  "EntryApp": { "Ref": "<入口应用String参数>" },
  "LogicalRegionId": { "Ref": "<命名空间String参数>" },
  "Name": { "Ref": "<泳道组名称String参数>" }
}
```

## 易错边界

- 把集群 `ClusterId`/`ClusterIds` 或部署分组 `Id` 当作应用 ID 填入 `AppId`、`AppIds`、`EntryApp`。
- `AppIds` 用单个字符串或逗号拼接字符串承载；把 `LogicalRegionId` 按集群侧口径当作可选而省略（本资源必填）；`EntryApp` 漏 `EDAS:` 前缀；`LogicalRegionId` 漏 `物理地域:` 前缀；`Name` 超 64 字符。
- 条件创建：资源与引用它的输出声明同一 `Condition`，条件为真时必填属性仍须齐全、格式与长度约束不变；选择参数、环境取值与条件名不得写入 `Properties`。
- 前提：应用与命名空间须已存在且 ID 正确；离线校验不能验证存在性、权限或创建是否成功。

## 官方来源

- [ALIYUN::EDAS::DeployGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-deploygroup#concept-2454932)
- [ALIYUN::EDAS::SwimmingLaneGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-swimminglanegroup#concept-6366780)

字段依据上述官方文档的离线 GetResourceType 属性摘要核对；未覆盖字段以编写时查询的官方 schema 为准。
