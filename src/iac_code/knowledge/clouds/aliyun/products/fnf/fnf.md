# 函数工作流 FnF ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/fnf/fnf.md`。适用于编写与复核阿里云 ROS 原生模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）中的函数工作流 FnF 资源，覆盖 `ALIYUN::FNF::Flow`（创建流程）与 `DATASOURCE::FNF::Flow`（按名称查询已有流程）。属性名、类型、枚举与输出属性以官方资源文档及 GetResourceType 属性摘要（离线提供）为准，来源链接见文末。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

本页同时覆盖 `DATASOURCE::FNF::Flows`（列表查询当前账号当前地域的已有流程，只读，输出 `FlowNames`、`Flows`）：属性与输出见「DATASOURCE::FNF::Flows 属性约束与输出」，完整 JSON 示例见「最小可复核示例」中的「流程列表查询示例（DATASOURCE::FNF::Flows）」小节；该类型的属性与输出同样以官方资源文档与 GetResourceType 属性摘要（离线提供）为准。

导航：资源关系与典型场景 → 属性约束 → 前置依赖与易错差异 → 通用模板编写规则 → 最小可复核示例 → 必要校验与边界 → 未覆盖项与官方来源。

## 资源关系与典型场景

| 类型 | 用途 | 必填属性 | 标识输出 |
| --- | --- | --- | --- |
| `ALIYUN::FNF::Flow` | 声明并创建流程定义 | `Name`、`Definition` | `Id` |
| `DATASOURCE::FNF::Flow` | 按名称查询已有流程，只读，不创建、不修改 | `FlowName` | `FlowId` |
| `DATASOURCE::FNF::Flows` | 列表查询已有流程，只读，不创建、不修改 | 离线摘要未列出必填属性（仅确认 `RefreshOptions`，可选） | `FlowNames`、`Flows` |

- 数据源的查询目标必须已存在于同一阿里云账号、同一地域；名称不存在时查询无法得到结果。
- `FlowName` 的常见取值方式：直接写流程名称字符串；`Ref` 引用已声明的 String 参数（查询栈外已有流程）；或 `Fn::GetAtt` 获取本栈已声明 `ALIYUN::FNF::Flow` 的 `Name` 输出（查询本栈创建的流程）。
- 典型场景：同一模板中用 `ALIYUN::FNF::Flow` 声明新流程，同时用 `DATASOURCE::FNF::Flow` 按名称查询另一已有流程，并在 `Outputs` 中引用流程标识与数据源查询结果作为可验证输出。新建流程的标识直接使用该资源的 `Fn::GetAtt` 输出即可，无需为它再建数据源。
- 先创建后查询的排序：经数据源查询同模板新建的流程时，让 `FlowName` 通过 `Fn::GetAtt` 引用该流程资源的 `Name` 输出，借助引用建立资源间依赖（ROS 通用机制），确保创建完成后再查询；也可显式声明 `DependsOn`。仅引用同一个参数不会在两个资源之间建立依赖。
- 单数与复数数据源选型：已知确切流程名称、需要单个流程详情（如 `Definition`、`RoleArn`）时用 `DATASOURCE::FNF::Flow`；需要枚举流程名称或批量获取流程信息时用 `DATASOURCE::FNF::Flows`（输出 `FlowNames`、`Flows`）。两者均为只读数据源，查询目标须已存在于同一阿里云账号、同一地域，输出属性集不同，不可互换。上文「名称不存在时查询无法得到结果」只适用于按名称查询的单数数据源；列表查询不针对某个流程名称。

## ALIYUN::FNF::Flow 属性约束

属性均直接位于 `Resources.<逻辑ID>.Properties` 下，类型为 String，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `Definition` | String | 是 | 遵循 FDL（Flow Definition Language）语法标准的流程定义；可直接 `Ref` 一个 String 参数传入 FDL 文本；FDL 语法细节离线摘要未包含，按 FnF 官方 FDL 文档填写 |
| `Name` | String | 是 | 流程名称；同一地域内唯一；创建后不可修改；完整命名规则（长度、字符集）见官方文档 |
| `Description` | String | 否 | 流程描述 |
| `ExecutionMode` | String | 否 | 执行模式；枚举 `Express`、`Standard`；默认值与两种模式的能力差异以官方文档为准 |
| `ExternalStorageLocation` | String | 否 | 流程的外部存储位置；取值格式及与 `ExecutionMode` 的组合约束离线摘要未给出，需要时查官方文档 |
| `RequestId` | String | 否 | 指定本次请求的 Request ID；不指定时系统随机生成；一般无需填写 |
| `RoleArn` | String | 否 | 流程执行时扮演角色（AssumeRole）所需的 RAM 角色 ARN；见「前置依赖与易错差异」 |

可用输出属性（`Fn::GetAtt`）：`CreatedTime`、`Id`、`LastModifiedTime`、`Name`。

## DATASOURCE::FNF::Flow 属性约束

属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `FlowName` | String | 是 | 待查询的已有流程名称；同一阿里云账号同一地域内唯一 |
| `RefreshOptions` | String | 否 | 栈更新时数据源资源的刷新策略；枚举 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源资源；默认值与 `Always` 的完整语义离线摘要未给出，不主动补齐 |

可用输出属性（`Fn::GetAtt`）：`CreateTime`、`Definition`、`Description`、`FlowId`、`FlowName`、`LastModifiedTime`、`RoleArn`、`Type`。可用 `Definition`、`RoleArn` 等输出核对已有流程的配置。

## DATASOURCE::FNF::Flows 属性约束与输出

`DATASOURCE::FNF::Flows` 为只读数据源，列表查询当前阿里云账号、当前地域内已有流程，不创建、不修改流程。属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象或列表项。离线官方摘要覆盖的属性如下：

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `RefreshOptions` | String | 否 | 栈更新时数据源资源的刷新策略；枚举 `Always`、`Never`；`Never` 表示栈更新时不刷新该数据源资源；默认值与 `Always` 的完整语义离线摘要未给出，不主动补齐 |

- 离线官方摘要仅确认 `RefreshOptions` 一个属性，未列出必填属性，也未覆盖其他筛选或分页属性；需要额外能力时先查询 ROS `GetResourceType`（`ResourceType=DATASOURCE::FNF::Flows`）或官方资源文档确认字段名与层级，不得凭 FnF ListFlows API/SDK 参数名推断 ROS 属性或嵌套层级，也不主动补齐可选属性。
- 可用输出属性（`Fn::GetAtt`）：`FlowNames`、`Flows`。`FlowNames` 为查询到的流程名称列表，可直接作为 `Outputs` 的可验证输出；`Flows` 为流程信息列表，其列表项内部字段离线摘要未给出，引用内部字段前先查官方 schema，不得凭单数数据源的输出字段推断。两者均为列表型输出，不能当作单个流程对象引用。
- 与单数数据源的输出不可互换：本类型没有 `FlowId`、`FlowName`、`Definition` 等单流程输出，`Fn::GetAtt` 只能取 `FlowNames`、`Flows`。
- 条件控制与输出引用（最小通用写法，尖括号内均为可替换占位符）：需要按参数取值决定是否执行列表查询时，在 `Conditions` 中声明 `{"<条件名>": {"Fn::Equals": [{"Ref": "<已声明的参数>"}, "<期望取值>"]}}`，第一个操作数引用参数；在该数据源资源与引用其输出的 `Outputs` 条目上设置同一个已声明的 `Condition`，输出形如 `{"Condition": "<条件名>", "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "FlowNames"]}}`。条件为假时资源不创建，未挂同一条件的输出会引用不存在的资源，因此资源与引用它的输出须挂同一条件。条件名、操作数顺序与取值按用户要求逐字落实；用户未要求条件时不写入 `Conditions`。
- 上述最小通用写法的占位符骨架见「最小可复核示例」中的「条件控制与输出引用最小示例（DATASOURCE::FNF::Flows）」小节；该小节全部命名为可替换占位符，用户明确指定命名时须逐字替换并保留，不得反过来用占位符或示例名称替代用户指定的命名。
- 查询结果取决于同账号同地域内实际存在的流程；模板离线校验不验证流程存在性与数量（见「必要校验与边界」）。

## 前置依赖与易错差异

- 角色授权前置：`RoleArn` 提供流程执行时扮演角色（assume role）所需的资源描述信息，即 RAM 角色 ARN。当流程定义需要调用其他云资源时，应预先准备允许 FnF 服务扮演、并授予相应权限的 RAM 角色；角色及其授权是流程执行的前置条件。模板只负责传入 ARN，角色是否存在、授权是否充分须另行确认，模板校验不覆盖这一点。ROS 属性层面 `RoleArn` 为可选：仅在用户明确要求或流程功能依赖时填写，不主动补齐。
- 输出属性名两套体系不可互换：资源侧用 `Id`、`CreatedTime`、`Name`；数据源侧用 `FlowId`、`CreateTime`、`FlowName`（拼写不同）。`Fn::GetAtt` 的属性名必须与目标资源类型的可用输出列表逐一核对。
- 数据源输出含 `Type`，但不含 `ExecutionMode`；不得对数据源使用 `Fn::GetAtt` 取 `ExecutionMode`。
- 单数与复数数据源输出不可互换：不得对 `DATASOURCE::FNF::Flows` 使用 `Fn::GetAtt` 取 `FlowId`、`FlowName`、`Definition` 等单流程输出，也不得对 `DATASOURCE::FNF::Flow` 取 `FlowNames`；详见「DATASOURCE::FNF::Flows 属性约束与输出」。
- `ALIYUN::FNF::Flow` 的官方属性摘要不含 `Type`、`EnvVars`；`Definition` 按官方摘要为 String（FDL 文本），不要凭记忆改写为 Json 对象属性。不得凭 FnF CreateFlow API/SDK 参数名推断 ROS 属性、输出或嵌套层级；需要确认时查询 ROS `GetResourceType`（`ResourceType=ALIYUN::FNF::Flow`）。
- `Name` 创建后不可修改：模板更新时保持原名，不要试图通过更新改名。

## 通用模板编写规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的名称均为可替换占位符。
- 占位符例外：上一条「本页示例中的名称均为可替换占位符」仅适用于占位符示例；「最小可复核示例」中的「流程列表查询示例（DATASOURCE::FNF::Flows）」使用固定指定、须逐字保留的命名，不属于可替换占位符，也不得用该例名称替代其他模板中用户指定的命名。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法属性，形式为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<输出属性>"]}`，第一个元素必须是已声明资源的逻辑 ID；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，以上两条规则相互独立，不得合并。
- 属性补齐边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如 `ExecutionMode`、`RoleArn`、`RefreshOptions`）可以介绍，但仅在用户要求或满足启用条件时写入。
- 用户用文字明确指定的执行模式、版本或规格必须落实到对应 ROS 属性并显式写入，即使等于服务默认值。
- 参数元数据逐项落实：用户明确指定的参数类型、`AllowedValues` 的取值与顺序、默认值及约束字段，按原样写入 `Parameters` 下对应参数定义，不得重排、增删或替换为自拟取值；未指定的可选元数据不主动补齐。
- 参数必填性与元数据边界：参数的必填性通过「不提供 `Default`」表达，无 `Default` 的参数由调用方在创建栈时提供取值；不要为表达必填而自行添加未经 ROS 模板语法确认的元数据字段。`Parameters` 的完整合法字段清单离线摘要未覆盖，需要本页未列出的约束或元数据字段时先查 ROS 官方模板语法，无法确认则如实说明。
- 每个资源显式写出 `Properties` 对象。
- 条件开关：需要按参数决定是否创建或查询时，用 `Conditions` 中的 `Fn::Equals` 比较参数取值，并在资源与输出上设置对应的 `Condition`；条件名必须已在 `Conditions` 中声明；条件名、操作数顺序与取值按用户要求逐字落实。
- 条件逐项声明：用户要求为参数的每个候选取值分别声明条件时，即使某个条件暂未被任何资源或输出引用，也须按用户给出的条件名逐项写入 `Conditions`，并逐项核对所用函数与操作数顺序；未被引用的条件不会创建额外资源，也不得因此省略。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按任务明确指定的字段和值填写。
- 任务必需但本页未覆盖或无法确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中如实标注，不虚构参数值或部署结论。
- 本页资源约束仅适用于上述两个资源类型，不据此删除模板中既有的其他资源；用户指定保留的命名与未授权改动的部分必须原样保留。
- 适用范围补充：上一条「上述两个资源类型」指 `ALIYUN::FNF::Flow` 与 `DATASOURCE::FNF::Flow`；本页另覆盖 `DATASOURCE::FNF::Flows`（见其专属章节），该类型的约束同样仅适用于自身，不据此删除模板中既有的其他资源。

## 最小可复核示例

以下为「声明流程＋按名称查询已有流程＋Outputs 引用双标识」的通用结构示例：逻辑 ID 与参数名均为可替换占位符，用户明确指定命名时按上文规则逐字保留。仅列出必填属性，不主动补齐可选属性；`Definition` 的实际值须按官方 FDL 文档填写。示例可通过 JSON 解析与下文离线校验。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "FlowNameParam": { "Type": "String" },
    "FlowDefinitionParam": { "Type": "String" },
    "ExistingFlowNameParam": { "Type": "String" }
  },
  "Resources": {
    "MyFlow": {
      "Type": "ALIYUN::FNF::Flow",
      "Properties": {
        "Name": { "Ref": "FlowNameParam" },
        "Definition": { "Ref": "FlowDefinitionParam" }
      }
    },
    "ExistingFlowQuery": {
      "Type": "DATASOURCE::FNF::Flow",
      "Properties": {
        "FlowName": { "Ref": "ExistingFlowNameParam" }
      }
    }
  },
  "Outputs": {
    "CreatedFlowId": { "Value": { "Fn::GetAtt": ["MyFlow", "Id"] } },
    "QueriedFlowId": { "Value": { "Fn::GetAtt": ["ExistingFlowQuery", "FlowId"] } },
    "QueriedDefinition": { "Value": { "Fn::GetAtt": ["ExistingFlowQuery", "Definition"] } }
  }
}
```

输出说明：`CreatedFlowId` 引用所创建流程的 `Id`；`QueriedFlowId`、`QueriedDefinition` 引用数据源查询结果，可作为交付复核的可验证输出。常见变体：

- 查询同模板新建的流程：将数据源 `FlowName` 改为 `{"Fn::GetAtt": ["MyFlow", "Name"]}`，建立先创建后查询的依赖（或显式 `DependsOn`）。
- 仅查询栈外已有流程：可去掉流程资源，只保留数据源。
- 其他查询结果（如 `RoleArn`、`Type`）可在 `Outputs` 中通过 `Fn::GetAtt` 数据源的对应输出属性按需补充。

### 流程列表查询示例（DATASOURCE::FNF::Flows）

下例为仅查询流程列表的最小完整模板：只声明一个 `DATASOURCE::FNF::Flows` 数据源资源，逻辑 ID 为 `Primary`，显式写出其 `Properties`；`RefreshOptions` 通过 `Ref` 引用 String 参数 `PrimaryRefreshOptions`，取值限枚举 `Always`、`Never`，由调用方提供，不设默认值、不添加未指定的元数据（`RefreshOptions` 本为可选属性，本例因需求明确要求而写入）；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "FlowNames"]}` 返回流程名称列表。仅使用示例中列出的资源、属性与输出。适用于只读列出或核对当前账号当前地域已有流程名称、不创建不修改流程的场景。本例的逻辑 ID、参数名、输出名与引用表达式为固定指定值，须逐字保留（见「通用模板编写规则」中的占位符例外）。本例不预置条件；若用户要求按参数取值控制是否查询与输出，按「通用模板编写规则」的条件开关规则与「DATASOURCE::FNF::Flows 属性约束与输出」中的最小条件控制写法添加 `Conditions`，并在资源与输出上设置同一已声明的 `Condition`，条件名、操作数顺序与取值按用户要求逐字落实。示例可通过 JSON 解析与下文离线校验。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRefreshOptions": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::FNF::Flows",
      "Properties": {
        "RefreshOptions": { "Ref": "PrimaryRefreshOptions" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": { "Value": { "Fn::GetAtt": ["Primary", "FlowNames"] } }
  }
}
```

输出说明：`PrimaryResult` 的表达式逐字为 `{"Fn::GetAtt": ["Primary", "FlowNames"]}`，取列表数据源的名称列表输出，可作为交付复核的可验证输出；`Fn::GetAtt` 第一个元素是已声明资源 `Primary` 的逻辑 ID，不能替换为参数名或伪参数。

### 条件控制与输出引用最小示例（DATASOURCE::FNF::Flows）

下例是「按参数取值决定是否执行列表查询与输出」的最小骨架，尖括号内均为可替换占位符（参数名、条件名、期望取值、资源逻辑 ID、输出名），不是固定命名，也不是可直接交付的取值；用户明确指定的命名、条件名、操作数顺序与取值必须逐字落实，不得用本骨架的占位符或「流程列表查询示例」的固定命名替代。仅在用户要求按参数取值控制查询与输出时使用；用户未要求条件时不写入 `Conditions`，改用上一小节的无条件最小模板。

```text
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<参数名>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<参数名>" }, "<期望取值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "DATASOURCE::FNF::Flows",
      "Condition": "<条件名>",
      "Properties": {}
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "FlowNames"] }
    }
  }
}
```

输入与结构说明：

- 选择参数为 String 且不设 `Default`，由调用方提供取值；条件比较所引用的参数须先在 `Parameters` 中声明。用户指定 `AllowedValues` 时按指定取值与顺序原样写入该参数定义，不重排、不增删。若要求为每个候选取值各声明一个条件，则每个条件都用 `Fn::Equals`，第一个操作数为 `{"Ref": "<参数名>"}`，第二个操作数为对应候选取值，即使某条件暂未被引用也逐项声明。
- `Condition` 在资源内与 `Type`、`Properties` 同级，在输出条目内与 `Value` 同级，均不位于 `Properties` 内部。`Conditions` 中的条件名与资源、输出上的 `Condition` 取值必须完全一致且已声明；条件为真时执行列表查询并输出结果，条件为假时资源不创建，引用其输出的条目须挂同一条件才不会求值。资源挂条件而输出不挂条件时，条件为假会使输出引用未创建的资源，属于错误写法。
- 资源显式写出 `Properties`；`DATASOURCE::FNF::Flows` 离线摘要未列出必填属性，仅确认可选的 `RefreshOptions`，因此用户未要求刷新策略时 `Properties` 可为空对象，不主动补齐；需要写入时 `RefreshOptions` 只能取 `Always` 或 `Never`，可直接字符串或用 `Ref` 引用已声明的 String 参数。
- 输出经 `Fn::GetAtt` 取已声明数据源资源的合法输出，本类型仅 `FlowNames`、`Flows`；第一个元素必须是已声明资源的逻辑 ID，不能替换为参数名或伪参数。取 `FlowNames` 得到流程名称列表，取 `Flows` 得到流程信息列表，其列表项内部字段须先查官方 schema。
- 适用于按环境或开关参数选择性列出当前账号当前地域已有流程的只读场景；查询结果仍取决于实际存在的流程，离线校验不验证流程存在性与数量。

## 必要校验与边界

- 离线校验（必做）：模板可被 JSON/YAML 解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源类型存在于官方目录；必填属性齐全（`ALIYUN::FNF::Flow`：`Name`、`Definition`；`DATASOURCE::FNF::Flow`：`FlowName`）；枚举取值合法（`ExecutionMode` 取 `Express`/`Standard`，`RefreshOptions` 取 `Always`/`Never`）；每个 `Ref`/`Fn::GetAtt` 目标已声明且属性名在对应类型的输出列表中；使用的 `Condition` 均已声明；用户指定的逻辑 ID、参数名、参数元数据（含 `AllowedValues` 的取值与顺序）与引用表达式逐字保留并逐项核对。
- `DATASOURCE::FNF::Flows` 专项核对：离线摘要未列出必填属性；`RefreshOptions` 若写入须取 `Always`/`Never`；`Fn::GetAtt` 目标属性仅限 `FlowNames`、`Flows`；使用其他属性前先查官方 schema；「流程列表查询示例」为固定命名示例，复用或复核时其逻辑 ID、参数名、输出名与引用表达式须逐字一致。
- 条件模板专项核对：`Fn::Equals` 的操作数顺序为「参数引用、期望取值」；资源与引用其输出的 `Outputs` 条目挂同一已声明条件；用户要求逐项声明的条件即使未被引用也已写入；条件名、参数名与输出名与用户指定值逐字一致。
- 字段查询顺序：先查本页与离线官方摘要；未覆盖字段再调用 ROS `GetResourceType` 元数据或官方文档检索。
- 在线校验：ROS `ValidateTemplate` 可确认模板通过云端校验，前提是 ROS API 元数据与网络可用。遇到元数据临时不可用或 DNS 解析失败时，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，说明仅完成离线结构校验，改用离线知识继续，不得把临时不可用当作 API 不受支持；在线校验不可用时不得宣称已通过。
- 边界：离线校验通过仅证明模板结构与引用正确，不代表流程存在性、角色权限、服务开通、部署或运行时健康已验证；不得据此宣称部署成功。

## 未覆盖项与查询时机

以下内容离线摘要未完整给出，涉及时应查询官方资源文档或 ROS `GetResourceType`，无法确认时在交付中说明：

- `Name` 的完整命名规则（长度、字符集）。
- FDL 语法细节（FnF 官方 FDL 文档）。
- `ExecutionMode` 的默认值与两种模式的能力差异。
- `ExternalStorageLocation` 的取值格式，及其与 `ExecutionMode` 是否存在组合约束。
- `RefreshOptions` 的默认值与取值 `Always` 的完整语义。
- `DATASOURCE::FNF::Flows` 除 `RefreshOptions` 外的完整属性列表（如筛选字段）、`Flows` 输出的列表项内部字段结构，以及该类型 `RefreshOptions` 的默认值。
- ROS `Parameters` 的完整合法元数据字段清单（本页仅覆盖 `Type`、`Default`、`AllowedValues`、`AssociationProperty`、`AssociationPropertyMetadata` 的用法），以 ROS 官方模板语法为准。
- `RoleArn` 对应角色的信任策略与授权细节（查 FnF 官方文档）。

## 官方来源

- `ALIYUN::FNF::Flow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-fnf-flow#concept-xsc-jmm-4fb
- `DATASOURCE::FNF::Flow`：https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flow
- `DATASOURCE::FNF::Flows`：https://help.aliyun.com/zh/ros/developer-reference/datasource-fnf-flows

URL 仅记录出处，不需要网络访问；未覆盖细节以官方文档与 `GetResourceType` 实时返回为准。