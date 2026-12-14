# 复用与查询已有 Hologres 实例

何时采用：模板需要读取一个已存在实例的信息（供输出、下游引用，或迁移、变配前核对），而不是创建实例。资源类型为 `DATASOURCE::Hologram::Instance`，按 `InstanceId` 查询单个实例详情，不创建、不修改、不重建实例。外部已有实例可能在栈外被调整规格或计费；查询结果要作为迁移、变配决策依据时，直接按第一节“迁移或变配前的核对顺序”依决策先后核对，读取当前值的前提见“栈更新时的刷新选择”。需要新实例时见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

页内查阅路径（按决策先后，按需直达对应小节，不必通读全页或再全局检索）：

1. 迁移或变配前核对：直接用第一节“迁移或变配前的核对顺序”清单。
2. 只读接线：先定接线方式（`InstanceId` 来源与参数绑定，见“两种接线方式怎么选”）。
3. 需要当前值时：定栈更新刷新策略（见“栈更新时的刷新选择（RefreshOptions）”）。
4. 需要开关时再挂条件（见“条件查询”）。
5. 最后定输出引用（见“输出与易错边界”）。

核实与重复查询边界：本页的必填属性、`RefreshOptions` 取值与 `Instance` 输出结构均已对照[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)正文核实，可直接据此写模板，无需再联网、全局检索或翻阅其他专题重复确认这些字段；对已核实字段做“再确认一遍”式的网页抓取或文档检索属于重复查询，不改变结论、只增加求解耗时（DNS 解析失败时整次调用空耗）。待核实项若不改变本次交付写法（如需求已明确指定引用表达式），也不必为交付外查，注明查询目标即可；仍待核实项（状态取值枚举、`Map` 内部字段取值写法、`Ref` 返回值）的外查顺序与无网络时的降级见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。

## 迁移或变配前的核对顺序

准备迁移栈外已有实例，或以其现状为变配基线时用本清单，不要逐项翻找字段。前置条件按决策先后：① 实例已存在、`InstanceId` 来源明确（见“两种接线方式怎么选”）；② 查询结果要作决策依据时，显式 `RefreshOptions: Always` 读当前值而非栈更新前的过期配置（规则见“栈更新时的刷新选择”）；③ 再按下面 1→4 步核对。以下字段均在 `Instance`（`Map`）输出内，语义出自[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)正文。

1. **先看实例状态与暂停原因**：读 `Status`（实例状态）与 `SuspendReason`（暂停原因），确认实例处于可作迁移或变配基线的状态；存在暂停原因时先澄清原因，再谈规格与计费，不要跳过状态直接比规格。官方摘录未给出状态取值枚举，具体状态判定查官方数据源文档，勿凭字段名推断。
2. **再定计费类型**：读 `PaymentType`（资源的支付类型），它决定下一步读哪些字段，先定计费再看期限；也决定变配时哪些规格字段生效（后付费实例忽略 `StorageSize`/`ColdStorageSize`，见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)）。官方摘录未列出该返回字段的字面取值，创建资源的计费别名集合不能当作数据源返回值的比较白名单；需要写 `Fn::Equals` 字面值比较时先核实实际返回取值，按计费语义分支即可。
3. **按计费类型分支读取到期与续费**：
   - **预付费**：核对 `ExpirationTime`（到期时间）与 `AutoRenewal`（是否开启自动续费；布尔值，`true` 已开启、`false` 未开启），据此安排迁移窗口与续费。
   - **按量付费**：官方正文明确按量付费类型没有到期时间，不得以 `ExpirationTime` 作判断依据；该字段为空不代表实例异常或已到期，也不套用预付费的到期与续费核对。
4. **最后取当前规格作迁移基线**：读 `Cpu`（CPU 核数）、`Memory`（内存，GB）、`StorageSize`（标准存储，GB），按需补 `ColdStorageSize`（低频存储空间）、`ComputeNodeCount`（计算节点数量；官方注明一个节点的典型配置为 16 核 32 GB 内存），需要网关维度时再补 `GatewayCount`、`GatewayCpu`（core）、`GatewayMemory`（GB）。以这些当前值作为迁移与变配的比较基线；读取当前值沿用上述 `Always` 刷新规则，不在此重复；变配方向与“至少一项严格变化”的判定见[创建与变配 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-provisioning.md)。

## 两种接线方式怎么选

`Properties.InstanceId`（string）是唯一必填属性（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）：

- **复用外部已有实例**（其他栈或手工创建）：实例 ID 由调用方提供，通常经 `String` 参数 `Ref` 传入（不写 `Default` 即必填），数据源不依赖本栈的创建资源。参数命名、类型映射与元数据规则见[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)。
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

## 栈更新时的刷新选择（RefreshOptions）

可选属性 `RefreshOptions` 的 AllowedValues 为 `Always`、`Never`，用于控制“资源栈更新时”数据源资源的刷新策略（[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）：

- `Never` 是默认值：更新资源栈时，从不刷新数据源资源。省略该属性不等于读取最新配置。
- `Always`：更新资源栈时，始终刷新数据源资源。

迁移、变配或依赖外部实例当前状态做决策时的选择规则：

- 需要核对实例“当前”规格、存储、计费或状态时，应显式写 `RefreshOptions: Always`，让本次栈更新重新读取实例信息，不能只依赖默认值。
- 沿用默认 `Never` 时，若实例已在栈外被调整（例如改了 `Cpu`、`StorageSize` 或 `PaymentType`），栈更新后查询结果仍可能是过期配置；据旧规格、旧存储或旧计费做迁移方案或变配决策，会低估或高估目标配置，也可能误判计费、容量、实例状态或升降配方向。
- 只有明确接受栈更新期间不重新读取实例信息（例如仅把初次查询结果作为稳定引用或输出，且后续栈更新不依赖其反映新状态）时，才沿用默认 `Never`；同栈实例更新后的取值优先直接读创建资源输出。
- 刷新策略只决定数据源在栈更新时是否重新读取实例信息。该资源始终是只读查询，不创建、不修改、不重建既有实例，也不接管其生命周期。
- `RefreshOptions` 是可选属性，该数据源唯一必填属性是 `InstanceId`。上述 `Always` 是需要以实例当前值作迁移、变配决策时的操作建议；需求限定“仅使用要求的字段、不另加策略”时不主动写入，也不因默认值是 `Never` 而补写其他未要求的字段。

## 条件查询

需要按参数开关决定是否查询时，在 `Conditions` 段用 `Fn::Equals` 比较参数引用与字面值定义条件，并把同一 `Condition` 同时挂在数据源资源与引用其结果的输出上，避免未启用分支的输出引用不存在的资源。仅在有明确要求时添加条件，不主动引入开关。

## 输出与易错边界

- 该数据源唯一的 `Fn::GetAtt` 输出属性是 `Instance`。官方数据源正文标注其类型为 `Map`，返回实例信息，常见字段如 `InstanceId`、`InstanceType`、`PaymentType`、`Cpu`、`Memory`、`StorageSize`、`ColdStorageSize`、`Status`、`SuspendReason`、`AutoRenewal`、`ExpirationTime`（完整字段与约束见[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance)）。
- 状态、计费、到期续费与规格字段的语义及按计费类型分支的读取先后，统一见上文“迁移或变配前的核对顺序”，不在此重复；这些字段同样受刷新策略影响，需要当前值时按“栈更新时的刷新选择”显式 `Always`。
- 官方摘录未展示从 `Instance` 这个 `Map` 内部字段取值的模板写法；不要凭 Map 类型或字段名推断嵌套路径、虚构 `Fn::GetAtt` 表达式，需要具体取值时先核对官方数据源文档中的示例或 ROS schema。
- 不要把 `ALIYUN::Hologram::Instance` 的扁平输出属性（如 `InstanceName`、`InstanceType`）套用到该数据源的 `Fn::GetAtt`，也不得凭其他数据源类推属性名。
- 对该数据源使用 `Ref` 的返回值语义未在离线证据中给出（待核实）。需求明确指定输出用 `{"Ref": "<数据源逻辑ID>"}` 时直接按需求书写，不改写成另一种写法，也不因待核实而拒写需求指定的表达式；交付正确性不依赖该返回值语义，无需为确认它外查或联网（无网络降级规则见核实专题），只在交付说明中注明语义待核实及查询目标（官方数据源文档 URL）即可。
- 迁移或变配前核对原规格时，若实例就在本栈创建，直接读创建资源的 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出更直接；实例外在于本栈时经本页数据源按“迁移或变配前的核对顺序”读取（当前值须显式 `Always`），避免按栈外旧规格或旧计费定迁移、变配目标。
- 把查询资源当成创建或修改手段是常见误用；查询依赖的实例必须已存在，或由同栈创建资源先行交付。
- 条件查询只给资源挂 `Condition`、漏挂引用其结果的输出，会导致未启用分支校验失败。

仍待核实项（如 `Instance` Map 内部字段在模板中的取值写法、`Ref` 返回值）的核实入口见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
