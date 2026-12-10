# 查询与复用已有实例（DATASOURCE::SearchEngine::Instances）

需要新实例时改用[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。

## 何时采用

目标实例已存在（跨栈复用、按实例 ID 或资源组盘点）时，声明本数据源做只读查询，把结果供其他资源或输出项引用。它不创建、不修改实例，也不是创建实例的前置依赖；实例在本栈新建时直接 `Fn::GetAtt` 取其 `InstanceId`/`Endpoint`，无需数据源。资源定义与完整属性以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)为准。

## 过滤条件（均为可选输入）

输入字段位于资源 `Properties` 下，均为直接子键，仅在需要时写入：

- `InstanceId`（string）：按实例 ID 过滤。取值可以是参数，也可以引用同栈实例资源的 `Fn::GetAtt` 输出 `InstanceId`，实现创建与查询的衔接。注意它是输入属性，不是输出属性。
- `ResourceGroupId`（string）：按资源组 ID 过滤，仅在需要按资源组筛选时填写。

## 栈更新时的刷新策略

`RefreshOptions`（string，可选）：数据源在栈更新时的刷新策略，资源 schema（`GetResourceType`）的 `AllowedValues` 为 `Always`、`Never`。官方描述摘录不完整（仅展开 `Never` 为栈更新时不刷新），默认值未给出，且[官方文档页](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)未列出该属性；需要指定刷新策略时先用 ROS `GetResourceType` 核实完整语义与默认值再写入，不要凭其他数据源资源的默认行为推断。只在需要控制栈更新时的刷新行为时填写。

## 输出与引用

可用输出属性（`Fn::GetAtt` 合法目标），只能通过 `Fn::GetAtt` 获取，不得写入 `Properties`：

- `InstanceIds`：匹配实例的 ID 列表。获取实例 ID 列表必须用它，不要误用输入属性名 `InstanceId`。
- `Instances`：实例详情列表。[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-searchengine-instances#concept-5dc1ec6)列出的列表项字段：`InstanceId`、`UserName`、`ChargeType`、`CommodityCode`、`CreateTime`、`UpdateTime`、`Description`、`InDebt`、`LockMode`、`Network`、`ResourceGroupId`、`Spec`、`Status`；其中 `CreateTime`/`UpdateTime` 按 ISO8601 标准以 UTC 时间表示，格式为 `yyyy-MM-ddTHH:mm:ssZ`。引用具体字段以官方文档为准，勿凭 API/SDK 返回结构推断 ROS 层级。

局部表达式：

```json
{ "Fn::GetAtt": ["<DataSourceLogicalId>", "InstanceIds"] }
```

## 条件化查询

需要按参数选择性执行查询时，给数据源资源挂 `Condition`，并让引用其结果的输出挂同一条件（条件先在模板 `Conditions` 中定义），避免条件不满足、资源未创建时输出取属性失败。资源局部片段（逻辑 ID、条件名与参数名以实际模板为准）：

```json
"SearchInstances": {
  "Type": "DATASOURCE::SearchEngine::Instances",
  "Properties": { "InstanceId": { "Ref": "InstanceId" } },
  "Condition": "QueryInstances"
}
```

对应输出项的取值局部片段：`"Value": {"Fn::GetAtt": ["SearchInstances", "InstanceIds"]}`，该输出项挂同一 `Condition`。

## 易错边界

- 本资源只读；需要新实例时用 `ALIYUN::SearchEngine::Instance`，见[新建搜索引擎实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)。
- 输入 `InstanceId` 与输出 `InstanceIds`/`Instances` 勿混用；实例资源的输出是 `InstanceId`/`Endpoint`，与数据源输出不同，两组不可互换。
- 查询结果反映查询时点的实例状态；栈更新时是否重新查询由 `RefreshOptions` 决定，排查「实例已变更但输出未变」类问题时先核对该策略。
