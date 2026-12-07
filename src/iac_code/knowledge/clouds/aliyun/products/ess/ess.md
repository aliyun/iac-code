# 弹性伸缩（Auto Scaling，ESS）ROS 模板知识

本页地址为 `knowledge://clouds/aliyun/products/ess/ess.md`，适用于阿里云 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）中弹性伸缩（ESS）资源的编写与离线核对，当前覆盖事件触发报警任务 `ALIYUN::ESS::AlarmTask` 与伸缩规则数据源 `DATASOURCE::ESS::ScalingRule` 的用途、必填与条件必填属性、依赖、条件约束及输出属性。其余 ESS 资源类型（如伸缩组、伸缩规则的创建资源）不在本页覆盖范围内，字段在使用前查询官方 schema（ROS `GetResourceType`）核对。本页口径仅用于模板生成与离线校验，不代表库存、权限、部署或运行时状态已验证。

相关 Wiki：
- [产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、常用函数等通用实践见该页）
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（参数类型、`NoEcho`、`AssociationProperty` 等通用规范见该页）

## 资源关系与典型场景

典型场景：为伸缩组配置报警任务并查询关联伸缩规则。

- 伸缩组是伸缩规则与报警任务的载体。`ALIYUN::ESS::AlarmTask` 通过 `Properties.ScalingGroupId` 关联伸缩组，监控指标达到阈值条件后执行 `Properties.AlarmAction` 中关联的伸缩规则（1–5 个 `ScalingRuleAri` 值），对应规则须已存在。
- `DATASOURCE::ESS::ScalingRule` 为只读数据源：按 `Properties.ScalingRuleId` 查询一条已存在伸缩规则的详情，不创建或修改云端资源，与报警任务无创建依赖；输出经 `Fn::GetAtt` 供其他资源属性或模板 Outputs 引用。若伸缩规则由本模板创建，优先直接引用该资源的合法输出属性；数据源更适合查询模板外已存在的规则。
- ID 以参数或字面量传入时，模板不自动保证目标资源存在，需由调用方或栈外资源保证；通过 `Ref` 引用模板内已声明资源时，ROS 建立隐式依赖。
- `AlarmAction` 使用伸缩规则的 ARI，可从规则数据源取得 `ScalingRuleAri`。查询数据源时传入普通 `ScalingRuleId`。`AlarmAction` 中的规则是否必须与 `ScalingGroupId` 同属一个伸缩组，离线材料未覆盖，需要时以官方文档核对。

本场景下的可验证核对项（仅限本场景，不构成产品全局限制）：
1. 报警任务 `Properties.ScalingGroupId` 的引用来源与数据源输出 `ScalingGroupId` 应指向同一伸缩组。
2. `Properties.AlarmAction` 中的规则 ARI 应与被查询规则的 `ScalingRuleAri` 输出对应。
3. 输出只能对已声明资源取其合法属性：报警任务取 `AlarmTaskId`，数据源取下节所列输出属性。

## ALIYUN::ESS::AlarmTask 字段约束

用途：为伸缩组创建事件触发（报警）任务，按统计周期采集云监控指标，在周期内达到阈值指定次数后执行关联的伸缩规则。

必填属性（均位于资源 `Properties` 下）：

| 属性路径 | 类型 | 约束 |
| --- | --- | --- |
| `Properties.ScalingGroupId` | string | 伸缩组 ID；可 `Ref` 已声明的对应资源或传入 ID 的 String 参数 |
| `Properties.AlarmAction` | list | 关联伸缩规则的 ARI 列表，长度 1–5（`Length: {Min: 1, Max: 5}`）；可写 JSON 数组字面量，也可通过 `Ref` 引用 `Json` 类型参数整体传入，由调用方提供值 |
| `Properties.MetricName` | string | 指标名；合法取值随 `MetricType` 变化：`system` 对应云监控系统指标，`custom` 对应上报的自定义指标；完整指标清单查官方文档，不要臆造指标名 |
| `Properties.Threshold` | number | 指标阈值；与 `Period`、`EvaluationCount`、`Statistics`、`ComparisonOperator` 配合构成触发条件 |

条件必填：`Properties.GroupId`（integer）为自定义指标所属应用分组 ID，`MetricType` 为 `custom` 时必须指定。

常用可选属性（仅在用户要求或条件必填时填写，不主动补齐默认值）：

| 属性路径 | 类型 | 约束 / 启用条件 |
| --- | --- | --- |
| `Properties.MetricType` | string | 枚举 `system` / `custom`；`system` 为云监控系统指标，`custom` 为上报到云监控的自定义指标 |
| `Properties.ComparisonOperator` | string | 指标值与阈值的比较运算符，枚举 `>=`、`<=`、`>`、`<` |
| `Properties.Period` | integer | 指标统计周期（秒），枚举 `15`、`60`、`120`、`300`、`900` |
| `Properties.Statistics` | string | 统计聚合方法，枚举 `Average`、`Minimum`、`Maximum` |
| `Properties.EvaluationCount` | integer | 触发伸缩规则前需达到阈值的次数，`Range: {Min: 1}` |
| `Properties.Dimensions` | list | 监控维度列表，至少 1 项（`Length: {Min: 1}`）；每项均需要字符串字段 `DimensionKey` 和 `DimensionValue` |
| `Properties.Name` | string | 任务名称 |
| `Properties.Description` | string | 任务描述 |

输出属性（`Fn::GetAtt`）：`AlarmTaskId`。

参数类型对应：`AlarmAction`（list）可用 `Json` 参数承载；`Threshold`（number）对应 `Number` 参数；`MetricName`、`ScalingGroupId`（string）对应 `String` 参数。参数元数据（如 `NoEcho`、`AssociationProperty`）只按用户要求填写，不主动添加。

## DATASOURCE::ESS::ScalingRule 字段约束

用途：按 ID 只读查询一条已存在的伸缩规则并返回其配置属性，不创建或修改资源；查询目标必须已存在。

属性（均位于资源 `Properties` 下）：

| 属性路径 | 类型 | 约束 |
| --- | --- | --- |
| `Properties.ScalingRuleId` | string | 必填；要查询的伸缩规则 ID，可 `Ref` 已声明的对应资源或传入 ID 的 String 参数 |
| `Properties.RefreshOptions` | string | 可选；资源栈更新时数据源的刷新策略，枚举 `Always` / `Never`；`Never` 表示栈更新时不刷新数据源 |

可用输出属性（`Fn::GetAtt`，共 24 项）：`AdjustmentType`、`AdjustmentValue`、`Alarms`、`Cooldown`、`DisableScaleIn`、`EstimatedInstanceWarmup`、`InitialMaxSize`、`MaxSize`、`MetricName`、`MinAdjustmentMagnitude`、`MinSize`、`PredictiveScalingMode`、`PredictiveTaskBufferTime`、`PredictiveValueBehavior`、`PredictiveValueBuffer`、`ScaleInEvaluationCount`、`ScaleOutEvaluationCount`、`ScalingGroupId`、`ScalingRuleAri`、`ScalingRuleId`、`ScalingRuleName`、`ScalingRuleType`、`StepAdjustments`、`TargetValue`。

注意：
- `ScalingRuleId` 既是必填输入属性也是输出属性；输出取回的是所查询规则的 ID。
- `ScalingRuleAri` 用于报警动作，`ScalingRuleId` 用于规则查询，`ScalingGroupId` 输出可核对规则所属伸缩组。
- `Alarms`、`StepAdjustments` 等复合输出的内部结构本页来源未展开，需要时查询官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 最短局部示例（占位符）

`<...>` 为占位符，逻辑 ID、参数名、输出名以用户指定为准并逐字保留；示例仅说明结构，不是完整模板答案。条件启用资源时，资源与引用其属性的输出须声明相同 `Condition`（见下文通用规则）：

```json
{
  "Resources": {
    "<报警任务逻辑ID>": {
      "Type": "ALIYUN::ESS::AlarmTask",
      "Properties": {
        "ScalingGroupId": {"Ref": "<伸缩组ID参数>"},
        "AlarmAction": {"Ref": "<报警动作Json参数>"},
        "MetricName": {"Ref": "<指标名参数>"},
        "Threshold": {"Ref": "<阈值参数>"}
      }
    },
    "<规则查询逻辑ID>": {
      "Type": "DATASOURCE::ESS::ScalingRule",
      "Properties": {"ScalingRuleId": {"Ref": "<伸缩规则ID参数>"}}
    }
  },
  "Outputs": {
    "<报警任务输出>": {"Value": {"Fn::GetAtt": ["<报警任务逻辑ID>", "AlarmTaskId"]}},
    "<规则ID输出>": {"Value": {"Fn::GetAtt": ["<规则查询逻辑ID>", "ScalingRuleId"]}}
  }
}
```

## 引用、命名与条件通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名、条件名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化场景 ID 不代表可以忽略当前用户的命名要求；本页只记录该通用规则，不写入任何场景的具体 ID。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（完整列表以 ROS 官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性：第一个元素必须是已声明资源的逻辑 ID，第二个元素必须属于该资源类型的可用输出属性列表（如 `ALIYUN::ESS::AlarmTask` 的 `AlarmTaskId`）；参数与伪参数不能作为被取属性的目标。两个运算符的合法目标集不同，分别适用，不得合并为同一组规则。
- 条件部署：需按参数取值启用/跳过资源或输出时，在 `Conditions` 中定义条件（常用 `Fn::Equals`，操作数通过 `Ref` 引用参数）；资源上声明 `Condition`，引用其属性的 `Outputs` 条目应携带相同 `Condition`，避免条件不满足时输出引用不存在的资源。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（未要求时不添加 `Period`、`Statistics`、`EvaluationCount`、`RefreshOptions` 等）；可选能力可以介绍，但须写明启用条件（如 `MetricType` 为 `custom` 时才需要 `GroupId`）后再使用。
- 用户以文字明确指定的模式、版本或规格要显式写入对应 ROS 属性，即使等于服务默认值；用户指定的命名及未授权改动的部分必须保留。
- `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写。
- 任务必需但本页未确认的字段，先查询目标官方 schema；无法确认时在交付说明中注明，不假定未核实的参数值或云端部署结果。

## 查询顺序与重试

1. 先读本页与随任务提供的离线官方产品资料，确认资源类型、必填属性、枚举、范围与输出；字段已覆盖时无需在线查询。
2. 本页未覆盖的字段、嵌套结构或版本差异，用 `aliyun_api_doc`（product `ros`、action `GetResourceType`，传入完整资源类型名）核对官方 schema。工具名以环境实际工具清单为准：若通用指引提到 `aliyun_api` 而环境只提供 `aliyun_api_doc`，改用后者，不要尝试调用不存在的工具。
3. 需要用法示例或概念说明时，用 `aliyun_doc_search` 检索官方文档；该工具依赖网络。检索 ROS 文档时传 `category_id=28850`，并用 `keywords` 给出检索词（如资源类型名或“ROS 函数”），减少无关结果与反复检索。
4. `GetResourceType` 元数据可能瞬时不可用：短暂等待后重试同一调用一次；仍失败则如实报告临时故障，改用官方文档 URL 核对，不得据此认定 API 或资源类型不受支持，也不要改用未核实的猜测值。
5. `aliyun_doc_search` 可能因 DNS/网络解析失败：重试一次，仍失败则回退本页与离线官方资料，并明确标注未核实项；搜索失败不等于官方文档不存在。
6. 模板校验失败时按“分析错误原因 → 对照本页或官方 schema 核对字段 → 修复 → 重新校验”有限重试（最多 5 轮）；同一错误仍无法解决时如实报告未解决项，不无限重试，也不改用未核实的猜测值。

## 必要离线校验

模板写入后回读并逐项核对：
- 用 Python `json`（或 YAML 解析器）解析模板，确认合法性；`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 资源 `Type` 拼写正确，每个资源显式给出 `Properties`；必填属性齐全（`ALIYUN::ESS::AlarmTask`：`AlarmAction`、`MetricName`、`ScalingGroupId`、`Threshold`；`DATASOURCE::ESS::ScalingRule`：`ScalingRuleId`）；`MetricType` 为 `custom` 时已填写 `GroupId`。
- 枚举、数值范围与列表长度符合本页约束。
- `Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 第一个元素为已声明资源，属性名在该资源可用输出列表内；参数类型与属性类型匹配。
- `Condition` 名称已在 `Conditions` 中定义；条件资源与其输出的条件一致。
- 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留，逐项核对。
- 模板生成与离线校验通过仅证明模板结构与引用正确，不验证库存、权限、部署或运行时健康，不得据此宣称云端部署结果。

## 官方来源

字段与约束摘自以下官方文档（离线提供，URL 仅记录出处，无需网络访问）：
- `ALIYUN::ESS::AlarmTask`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask#concept-kb5-svz-qgb
- `DATASOURCE::ESS::ScalingRule`：https://help.aliyun.com/zh/ros/developer-reference/datasource-ess-scalingrule

字段、枚举与输出如有版本差异，以 ROS `GetResourceType` 官方 schema 实时核对为准。
