# 复用与查询已有 Hologres 实例

何时采用：模板需要读取一个已存在实例的信息（供输出、下游引用或变配前核对），而不是创建实例。资源类型为 `DATASOURCE::Hologram::Instance`，按 `InstanceId` 查询单个实例详情，不创建、不修改实例。需要新实例时见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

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

## 刷新策略（RefreshOptions）

可选属性，官方 AllowedValues：`Always`、`Never`。`Never` 表示栈更新时不刷新数据源（描述在摘录中截断）；`Always` 的完整语义与默认值未给出（待核实）。需要栈更新时同步实例最新状态的场景，先经[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)或 `GetResourceType` 核实刷新行为再选择，不依赖未确认的默认行为。

## 输出与易错边界

- 该数据源唯一的 `Fn::GetAtt` 输出属性是 `Instance`。现有摘要只给出属性名，未给出类型与内部结构（待核实）；不得假定其为对象或凭字段名推断子字段路径，需要嵌套取值时先查官方 DATASOURCE 文档或 `GetResourceType`。
- 不要把 `ALIYUN::Hologram::Instance` 的扁平输出属性（如 `InstanceName`、`InstanceType`）套用到该数据源的 `Fn::GetAtt`，也不得凭其他数据源类推属性名。
- 对该数据源使用 `Ref` 的返回值语义未在离线证据中给出（待核实）。需求明确指定输出用 `{"Ref": "<数据源逻辑ID>"}` 时按需求书写，同时说明该返回值语义需查官方文档确认，不改写成另一种写法。
- 变配前核对原规格时，若实例就在本栈创建，直接读创建资源的 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出更直接；只有实例外在于本栈时才需要数据源，且其 `Instance` 内部结构待核实。变配方向与规格字段的判定见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。
- 把查询资源当成创建或修改手段是常见误用；查询依赖的实例必须已存在，或由同栈创建资源先行交付。
- 条件查询只给资源挂 `Condition`、漏挂引用其结果的输出，会导致未启用分支校验失败。

待核实项的核实入口见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
