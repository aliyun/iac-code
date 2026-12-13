# 复用与查询已有 Hologres 实例

何时采用：模板需要读取一个已存在实例的信息（供输出、下游引用，或迁移、变配前核对），而不是创建实例。资源类型为 `DATASOURCE::Hologram::Instance`，按 `InstanceId` 查询单个实例详情，不创建、不修改、不重建实例。外部已有实例可能在栈外被调整规格或计费；当查询结果要作为迁移、变配决策依据时，先按“栈更新时的刷新选择”确定是否重新读取。需要新实例时见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

## 两种接线方式怎么选

`Properties.InstanceId`（string）是唯一必填属性（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）：

- **复用外部已有实例**（其他栈或手工创建）：实例 ID 由调用方提供，通常经 `String` 参数 `Ref` 传入，数据源不依赖本栈的创建资源。
- **同栈创建后查询**：`Properties.InstanceId` 用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 取创建资源的已核实输出属性；引用形成隐式依赖，保证先创建后查询。

最短局部片段（尖括号为占位符，仅示意结构，非完整模板）：

```json
{
  "Type": "DATASOURCE::Hologram::Instance",
  "Properties": {
    "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
  }
}
```

查询外部实例时把 `InstanceId` 改为 `{ "Ref": "<参数名>" }`。

## 条件查询

需要按参数开关决定是否查询时，在 `Conditions` 段用 `Fn::Equals` 比较参数引用与字面值定义条件，并把同一 `Condition` 同时挂在数据源资源与引用其结果的输出上，避免未启用分支的输出引用不存在的资源。仅在有明确要求时添加条件，不主动引入开关。

## 栈更新时的刷新选择（RefreshOptions）

可选属性 `RefreshOptions` 的 AllowedValues 为 `Always`、`Never`，用于控制“资源栈更新时”数据源资源的刷新策略（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）：

- `Never` 是默认值：更新资源栈时，从不刷新数据源资源。省略该属性不等于读取最新配置。
- `Always`：更新资源栈时，始终刷新数据源资源。

迁移、变配或依赖外部实例当前状态做决策时的选择规则：

- 需要核对实例“当前”规格、存储、计费或状态时，应显式写 `RefreshOptions: Always`，让本次栈更新重新读取实例信息，不能只依赖默认值。
- 沿用默认 `Never` 时，若实例已在栈外被调整（例如改了 `Cpu`、`StorageSize` 或 `PaymentType`），栈更新后查询结果仍可能是过期配置；据旧规格、旧存储或旧计费做迁移方案或变配决策，会低估或高估目标配置，也可能误判计费、容量、实例状态或升降配方向。
- 只有明确接受栈更新期间不重新读取实例信息（例如仅把初次查询结果作为稳定引用或输出，且后续栈更新不依赖其反映新状态）时，才沿用默认 `Never`；同栈实例更新后的取值优先直接读创建资源输出。
- 刷新策略只决定数据源在栈更新时是否重新读取实例信息。该资源始终是只读查询，不创建、不修改、不重建既有实例，也不接管其生命周期。

## 输出与易错边界

- 该数据源唯一的 `Fn::GetAtt` 输出属性是 `Instance`。官方数据源正文标注其类型为 `Map`，返回实例信息，常见字段如 `InstanceId`、`InstanceType`、`PaymentType`、`Cpu`、`Memory`、`StorageSize`、`ColdStorageSize`、`Status`、`AutoRenewal`、`ExpirationTime`（完整字段与约束见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）。
- 与迁移、变配或计费状态核对直接相关的已核实字段语义：`AutoRenewal` 为布尔值，`true` 表示已开启自动续费、`false` 表示未开启自动续费；`ExpirationTime` 为到期时间，按量付费类型没有到期时间；`ComputeNodeCount` 为计算节点数量，官方约束注明一个节点的典型配置为 16 核 32 GB 内存（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）。这些字段同样受刷新策略影响，需要当前值时按上节规则显式 `Always`。
- 官方摘录未展示从 `Instance` 这个 `Map` 内部字段取值的模板写法；不要凭 Map 类型或字段名推断嵌套路径、虚构 `Fn::GetAtt` 表达式，需要具体取值时先核对官方数据源文档中的示例或 ROS schema。
- 不要把 `ALIYUN::Hologram::Instance` 的扁平输出属性（如 `InstanceName`、`InstanceType`）套用到该数据源的 `Fn::GetAtt`，也不得凭其他数据源类推属性名。
- 对该数据源使用 `Ref` 的返回值语义未在离线证据中给出（待核实）。需求明确指定输出用 `{"Ref": "<数据源逻辑ID>"}` 时按需求书写，同时说明该返回值语义需查官方文档确认，不改写成另一种写法。
- 迁移或变配前核对原规格时，若实例就在本栈创建，直接读创建资源的 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出更直接；实例外在于本栈时经本页数据源读取，并按刷新策略决定是否显式 `Always`，避免按栈外旧规格或旧计费定迁移、变配目标。变配方向与规格字段的判定见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- 把查询资源当成创建或修改手段是常见误用；查询依赖的实例必须已存在，或由同栈创建资源先行交付。
- 条件查询只给资源挂 `Condition`、漏挂引用其结果的输出，会导致未启用分支校验失败。

仍待核实项（如 `Instance` Map 内部字段在模板中的取值写法、`Ref` 返回值）的核实入口见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
