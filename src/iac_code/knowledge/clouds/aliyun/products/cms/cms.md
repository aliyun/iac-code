# 云监控（CloudMonitor）CMS ROS 参考

适用范围：阿里云云监控（CloudMonitor，产品代号 CMS）原生 ROS 模板（JSON/YAML）中指标命名空间（Namespace，指标仓库）的创建与查询，覆盖资源 `ALIYUN::CMS::Namespace` 与数据源 `DATASOURCE::CMS::Namespace` 的用途、属性约束、输出属性与引用依赖。本页地址：`knowledge://clouds/aliyun/products/cms/cms.md`；通用模板结构、条件部署、复杂函数与 Outputs 约定见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。字段与约束依据文末官方来源及离线 ROS `GetResourceType` 属性摘要核对，摘要截断处已在正文标注。本页仅支撑模板生成与离线静态校验，不宣称已验证云端部署、库存、权限或运行时健康。

本页同时覆盖报警联系人资源 `ALIYUN::CMS::Contact`（创建型）：必填字段、`Channels` 的 Json 参数引用、完整 JSON 示例与最小条件控制写法见下文「ALIYUN::CMS::Contact（创建报警联系人）」章节。该资源的约束仅适用于其自身，独立于命名空间两类资源，字段依据同一官方来源体系与离线 ROS `GetResourceType` 属性摘要核对，按具体资源分别适用。

本页同时覆盖报警规则通知目标资源 `ALIYUN::CMS::MetricRuleTargets`（创建型，为指定报警规则绑定通知目标）：必填字段 `RuleId`、`Targets` 的类型与列表长度约束、`Json` 参数承载与 `NoEcho` 写法、输出属性 `Arns`/`Ids` 与完整 JSON 示例见下文「ALIYUN::CMS::MetricRuleTargets（绑定报警规则通知目标）」章节。该资源的约束仅适用于其自身，与命名空间两类资源、报警联系人资源各自独立适用，字段依据同一官方来源体系与离线 ROS `GetResourceType` 属性摘要核对，按具体资源分别适用。

本页同时覆盖服务可观测性资源 `ALIYUN::CMS2::ServiceObservability`（创建型）：必填字段 `Type`、`Workspace` 的取值约束、输出属性 `Workspace`、完整 JSON 示例与最小条件控制局部片段见下文「ALIYUN::CMS2::ServiceObservability（创建服务可观测性）」章节。该资源属于 `CMS2` 类型命名空间，与本页 `ALIYUN::CMS::*` 各资源前缀不同，不得互相改写；其约束仅适用于自身，字段依据同一官方来源体系与离线 ROS `GetResourceType` 属性摘要核对，按具体资源分别适用。

## 导航与查询顺序

1. 两类资源的已核实字段（必填项、AllowedPattern、AllowedValues、输出属性）直接采用本页。
2. 通用模板写法、Outputs 的 Label 约定、Fn::Sub / Fn::Select 等函数用法：查 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
3. 本页未覆盖的字段、取值语义或疑似版本差异：用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 查询目标资源 schema，或 `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`）；无法确认时在交付中说明，不臆造取值。
4. 临时故障重试：GetResourceType 返回“temporarily unavailable”或文档搜索出现名称解析失败属于临时故障，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，改用本页已核实字段继续，不得据此判定 API 不受支持。
5. 运行环境可能没有 `aliyun_api` 工具（云端 `ValidateTemplate` 不可执行）：改用离线静态校验（见「离线校验清单」），不宣称已完成云端校验。
6. 报警联系人 `ALIYUN::CMS::Contact` 的已核实字段（必填项、输出属性）与完整示例直接采用下文「ALIYUN::CMS::Contact（创建报警联系人）」章节；上文第 1 条中的“两类资源”指 Namespace 的创建资源与数据源；`Channels` 内部结构等本页未覆盖细节同样按第 3 条查询官方 schema。
7. 报警规则通知目标 `ALIYUN::CMS::MetricRuleTargets` 的已核实字段（`RuleId`、`Targets` 必填，`Targets` 列表长度 1–5，输出属性 `Arns`、`Ids`）与完整示例直接采用下文「ALIYUN::CMS::MetricRuleTargets（绑定报警规则通知目标）」章节；上文第 1 条中的“两类资源”仍指 Namespace 的创建资源与数据源；`Targets` 列表项内部结构等本页未覆盖细节按第 3 条查询官方 schema，查询遇临时故障按第 4 条重试，无云端校验工具时按第 5 条改用离线校验。
8. 服务可观测性 `ALIYUN::CMS2::ServiceObservability` 的已核实字段（`Type`、`Workspace` 必填，`Type` 取值 `apm`/`rum`，输出属性 `Workspace`）、完整示例与最小条件控制局部片段直接采用下文「ALIYUN::CMS2::ServiceObservability（创建服务可观测性）」章节；上文第 1 条中的“两类资源”仍指 Namespace 的创建资源与数据源；其他部署模式的条件必选项等本页未覆盖细节按第 3 条查询官方 schema，查询遇临时故障按第 4 条重试，无云端校验工具时按第 5 条改用离线校验。

## ALIYUN::CMS::Namespace（创建命名空间）

用途：创建云监控自定义监控命名空间（指标仓库），用于存储自定义监控数据，属于创建型资源。

属性均为 `Properties` 下的平铺字符串字段，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`，无嵌套配置对象：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Namespace` | string | 是 | 命名空间名称；`AllowedPattern: ^[-a-z0-9]+$`，仅允许小写字母、数字和连字符（-） |
| `Description` | string | 否 | 命名空间描述 |
| `Specification` | string | 否 | 数据存储时长规格；`AllowedValues: cms.s1.large, cms.s1.xlarge, cms.s1.2xlarge, cms.s1.3xlarge, cms.s1.6xlarge, cms.s1.12xlarge`。已核实 `cms.s1.large` 对应 15 天数据存储；其余规格的存储时长在离线摘要中被截断，使用前以官方文档或 GetResourceType 确认，不得按规格名推断或编造数值 |

`Fn::GetAtt` 可用输出属性：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace

## DATASOURCE::CMS::Namespace（查询已有命名空间）

用途：按名称查询已存在命名空间的信息，属于只读数据源，不创建、不修改、不管理命名空间。查询目标必须实际存在：由同模板资源创建，或云上已有。

属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Namespace` | string | 是 | 待查询的指标仓库（命名空间）名称。离线摘要未对该属性列出 `AllowedPattern`，不得把创建资源的模式约束类推到数据源 |
| `RefreshOptions` | string | 否 | 堆栈更新时数据源的刷新策略；`AllowedValues: Always, Never`。已核实 `Never` 表示堆栈更新时不刷新数据源；`Always` 的完整语义在离线摘要中被截断，以官方文档确认 |

`Fn::GetAtt` 可用输出属性：`CreateTime`、`Description`、`ModifyTime`、`Namespace`、`Specification`。与创建资源的输出属性列表恰好相同，但引用目标仍须是已声明的对应资源。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace

## 资源关系与典型场景：先创建后查询

在同一栈中先创建命名空间、再由数据源查询时：

- 数据源的 `Namespace` 属性通过 `{"Fn::GetAtt": ["<命名空间资源ID>", "Namespace"]}` 指向已创建资源，ROS 依据该内在引用建立隐式依赖——先创建命名空间，再执行数据源查询。
- 若数据源 `Namespace` 使用字面量名称、与资源无内在引用，必须用 `DependsOn` 显式声明对创建资源的依赖，否则查询可能先于创建执行而查不到命名空间。
- 命名空间已存在于栈外时：数据源的 `Namespace` 由调用方提供实际名称（如 `{"Ref": "<已声明参数>"}` 引用已声明的 String 参数），无需创建资源，也不建立对创建资源的依赖，但须自行保证该名称真实存在。
- 可导出的输出：两类资源的上述输出属性均可经 `Fn::GetAtt` 作为 Outputs 的 Value（如命名空间名称、存储规格、创建/修改时间）；按 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 约定，所有输出变量必须定义 `Label`。
- 需要按环境或开关差异化部署时：在 `Conditions` 中定义条件（常用 `Fn::Equals` 比较参数的 `Ref` 与字面量），并为资源与输出挂 `Condition`；这是 ROS 通用能力，是否使用以用户要求为准，不主动添加。

最短局部示例（尖括号内容均为占位符，实际生成时必须逐字采用用户指定的命名，不构成命名建议）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<命名空间名称参数>": { "Type": "String" }
  },
  "Resources": {
    "<命名空间资源ID>": {
      "Type": "ALIYUN::CMS::Namespace",
      "Properties": {
        "Namespace": { "Ref": "<命名空间名称参数>" }
      }
    },
    "<命名空间查询ID>": {
      "Type": "DATASOURCE::CMS::Namespace",
      "Properties": {
        "Namespace": { "Fn::GetAtt": ["<命名空间资源ID>", "Namespace"] }
      }
    }
  },
  "Outputs": {
    "<输出ID>": {
      "Label": "<输出标签>",
      "Value": { "Fn::GetAtt": ["<命名空间查询ID>", "Specification"] }
    }
  }
}
```

示例中 `<命名空间名称参数>` 必须是已声明的 String 参数，取值须匹配 `^[-a-z0-9]+$`；未展示的可选属性一律不主动补齐。

## ALIYUN::CMS::Contact（创建报警联系人）

用途：创建云监控报警联系人（报警通知对象），用于接收报警通知，属于创建型资源，与命名空间资源相互独立。本节约束仅适用于 `ALIYUN::CMS::Contact`，不据此删除或改写其他非目标资源；联系人分组等其他资源类型未在本页核实，需要时查询目标官方 schema。

属性均为 `Properties` 下的平铺字段，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`，无嵌套配置对象：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Channels` | map（Json） | 是 | 报警通知渠道配置，取值为 JSON 对象（映射）。经参数传入时，对应参数 `Type` 必须为 `Json` 并以 `Ref` 引用，不要用 String 参数承载 JSON 映射；渠道内部子键及其取值约束在离线摘要中未给出，需要填写具体渠道时以官方文档或 `GetResourceType` 核对，不得凭字段名或 API/SDK 参数推断、编造渠道键 |
| `ContactName` | string | 是 | 报警联系人名称。离线摘要未给出长度或字符模式约束，需要确认时查询官方 schema，不得套用其他资源（如 `ALIYUN::CMS::Namespace`）的命名模式 |
| `Describe` | string | 是 | 报警联系人描述。易错差异：本资源描述字段名为 `Describe` 且必填；`ALIYUN::CMS::Namespace` 的描述字段名为 `Description` 且可选，二者不得混用字段名或类推必填性 |

三个属性按离线摘要均为必填，属于必须补充的范围，即使用户未逐一提及也须补齐；其他部署模式的条件必选项与其他可选属性以对应官方资源定义为准，未列出的可选属性不主动补齐。

输入与参数约束：

- `Channels` 由调用方提供时，声明 `"Type": "Json"` 的参数并以 `{"Ref": "<参数名>"}` 引用。
- 渠道配置可能含敏感信息：用户要求取值不回显时，在承载它的参数定义内写 `"NoEcho": true`（与 `Type` 同级）；`NoEcho` 是 `Parameters` 下对应参数的元数据，不是资源属性，不得写入 `Properties`，设为 true 后该参数值在查询接口中不回显。
- 所有参数由调用方提供时，不添加 `Default`；参数的 `AssociationProperty`、`AssociationPropertyMetadata` 等元数据位于 `Parameters` 下对应参数定义内，只按用户明确指定的字段和值填写。

`Fn::GetAtt` 可用输出属性：仅 `ContactName`（离线摘要核实的唯一输出属性）。`Ref` 该资源的返回值语义离线材料未给出，不得断言；需要联系人名称时优先使用已核实的 `{"Fn::GetAtt": ["<联系人逻辑ID>", "ContactName"]}`，用户明确指定其他合法写法时逐字照办。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-contact#concept-2517124

### 完整示例：创建单个报警联系人（参数全部由调用方提供）

适用场景：无条件创建一个报警联系人并导出其名称的最小模板。唯一资源逻辑 ID 为 `Primary`，显式给出 `Properties`，三个必填属性全部经 `Ref` 引用已声明参数：`Channels` 引用 `Json` 参数 `PrimaryChannels`（`NoEcho: true`，敏感渠道配置不回显），`ContactName` 引用 `String` 参数 `PrimaryContactName`，`Describe` 引用 `String` 参数 `PrimaryDescribe`。所有参数不设默认值，取值由调用方在部署时提供。输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "ContactName"]}` 导出已核实的联系人名称输出属性。本例不添加任何未要求的资源、属性、输出或条件；示例中的逻辑 ID、参数名与输出名为本例逐字指定的命名，仅在本例中照用，其他任务须逐字采用用户指定的命名，不得以本例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryChannels": { "Type": "Json", "NoEcho": true },
    "PrimaryContactName": { "Type": "String" },
    "PrimaryDescribe": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CMS::Contact",
      "Properties": {
        "Channels": { "Ref": "PrimaryChannels" },
        "ContactName": { "Ref": "PrimaryContactName" },
        "Describe": { "Ref": "PrimaryDescribe" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Label": "报警联系人名称",
      "Value": { "Fn::GetAtt": ["Primary", "ContactName"] }
    }
  }
}
```

示例说明与适用条件：

- `PrimaryChannels` 为 `Json` 类型参数并声明 `NoEcho: true`，参数值在查询回显中隐藏，适合传入含敏感信息的渠道配置；map 结构须由调用方完整提供，子键取值以官方 schema 为准。
- `PrimaryContactName`、`PrimaryDescribe` 为 `String` 参数，分别经 `Ref` 传入必填属性 `ContactName`、`Describe`；三个必填属性缺一即不满足约束。
- 输出 `PrimaryResult` 的 `Value` 为 `{"Fn::GetAtt": ["Primary", "ContactName"]}`，`ContactName` 是该资源已核实的输出属性；输出按本页约定定义 `Label`（`Label` 为输出元数据，不新增资源、属性或输出）。
- 本例仅使用上述资源、属性与输出，适用于只创建一个报警联系人的场景；该最小资源选择不得推广为产品全局限制，也不得据此在修改既有模板时删除其他非目标资源。用户要求条件控制时按下文局部片段叠加，不改变本例的字段与引用核对方式。

## ALIYUN::CMS::MetricRuleTargets（绑定报警规则通知目标）

用途：为 `RuleId` 指定的云监控报警规则设置报警通知目标列表 `Targets`，属于创建型资源。离线摘要已核实的属性为 `RuleId` 与 `Targets`，其中不含创建报警规则本身的字段；`RuleId` 指向的报警规则须实际存在：取值由调用方提供云上已有的真实 ID，或引用同栈中创建该规则的资源（报警规则本身的创建资源类型未在本页核实，需要时查询目标官方 schema）。本节约束仅适用于 `ALIYUN::CMS::MetricRuleTargets`，不据此删除或改写其他非目标资源。

属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`；`Targets` 为列表，列表项路径为 `Resources.<逻辑ID>.Properties.Targets[i]`，列表项内部字段（结构未在离线摘要给出）属于列表项自身，不是 `Properties` 下的平铺属性：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `RuleId` | string | 是 | 报警规则 ID（The ID of the alert rule）。离线摘要未给出长度或字符模式约束，不得套用 `ALIYUN::CMS::Namespace` 的 `AllowedPattern`；经参数传入时用 `String` 参数并以 `Ref` 引用 |
| `Targets` | list | 是 | 报警通知目标列表；`Length: {"Min": 1, "Max": 5}`，即至少 1 项、至多 5 项。列表项内部结构与取值约束在离线摘要中未给出，需要填写具体目标时以官方文档或 `GetResourceType` 核对，不得凭字段名或 API/SDK 参数推断、编造列表项字段 |

两个属性按离线摘要均为必填，属于必须补充的范围，即使用户未逐一提及也须补齐；其他部署模式的条件必选项与其他可选属性以对应官方资源定义为准，未列出的可选属性不主动补齐。

输入与参数约束：

- `Targets` 为 list 结构，经参数传入时声明 `"Type": "Json"` 的参数并以 `{"Ref": "<参数名>"}` 引用（与 `ALIYUN::CMS::Contact` 的 `Channels` 用 `Json` 参数承载 map 的做法一致），不要用 String 参数承载列表；列表项数量须由调用方取值满足 1–5 的约束。
- `RuleId` 经参数传入时声明 `"Type": "String"` 的参数并以 `Ref` 引用；用户明确指定引用目标（包括改为引用另一个已声明参数）时逐字照办，只改动该表达式，其余字段与取值保持不变。
- 用户要求取值不回显或题面指定时，在承载 `Targets` 的参数定义内写 `"NoEcho": true`（与 `Type` 同级）；`NoEcho` 是 `Parameters` 下对应参数的元数据，不是资源属性，不得写入 `Properties`，设为 true 后该参数值在查询接口中不回显。
- 所有参数由调用方提供时不添加 `Default`；参数的 `AssociationProperty`、`AssociationPropertyMetadata` 等元数据位于 `Parameters` 下对应参数定义内，只按用户明确指定的字段和值填写。

`Fn::GetAtt` 可用输出属性：`Arns`、`Ids`。`Ref` 该资源的返回值语义离线材料未给出，不得断言；用户未指定引用写法而需要目标标识时优先使用已核实的 `{"Fn::GetAtt": ["<逻辑ID>", "Ids"]}`，需要目标 ARN 时使用 `Arns`；用户明确指定其他合法写法时逐字照办。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-metricruletargets#concept-1936923

### 完整示例：为一条报警规则绑定通知目标（参数全部由调用方提供）

适用场景：无条件为一条已有报警规则绑定通知目标并导出目标标识的最小模板。唯一资源逻辑 ID 为 `Primary`，显式给出 `Properties`，两个必填属性全部经 `Ref` 引用已声明参数：`RuleId` 引用 `String` 参数 `PrimaryRuleId`，`Targets` 引用 `Json` 参数 `PrimaryTargets`（`NoEcho: true`，取值不回显）。所有参数不设默认值，取值由调用方在部署时提供。输出 `PrimaryResult` 通过 `{"Fn::GetAtt": ["Primary", "Ids"]}` 导出已核实的 `Ids` 输出属性。本例不添加任何未要求的资源、属性、输出或条件；示例中的逻辑 ID、参数名与输出名为本例逐字指定的命名，仅在本例中照用，其他任务须逐字采用用户指定的命名，不得以本例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRuleId": { "Type": "String" },
    "PrimaryTargets": { "Type": "Json", "NoEcho": true }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CMS::MetricRuleTargets",
      "Properties": {
        "RuleId": { "Ref": "PrimaryRuleId" },
        "Targets": { "Ref": "PrimaryTargets" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Label": "报警通知目标标识列表",
      "Value": { "Fn::GetAtt": ["Primary", "Ids"] }
    }
  }
}
```

示例说明与适用条件：

- `PrimaryRuleId` 为 `String` 参数，经 `Ref` 传入必填属性 `RuleId`，取值须是实际存在的报警规则 ID；本例不创建报警规则本身，需要同栈创建时查询对应资源的官方 schema。
- `PrimaryTargets` 为 `Json` 参数并声明 `NoEcho: true`，以 `Ref` 传入必填属性 `Targets`，参数值在查询回显中隐藏；列表须由调用方完整提供，项数在 1–5 之间，列表项结构以官方 schema 为准，本例不编造列表项字段。
- 输出 `PrimaryResult` 的 `Value` 为 `{"Fn::GetAtt": ["Primary", "Ids"]}`，`Ids` 是该资源已核实的输出属性；输出按本页约定定义 `Label`（`Label` 为输出元数据，不新增资源、属性或输出）。
- 本例仅使用上述资源、属性与输出，适用于只绑定一条报警规则通知目标的场景；该最小资源选择不得推广为产品全局限制，也不得据此在修改既有模板时删除其他非目标资源。用户要求条件控制时按下文局部片段叠加，不改变本例的字段与引用核对方式。

## ALIYUN::CMS2::ServiceObservability（创建服务可观测性）

用途：创建云监控服务可观测性（Service Observability）实例，属于创建型资源。类型前缀为 `CMS2`，与本页 `ALIYUN::CMS::*` 各资源不同，书写类型时必须逐字保留 `ALIYUN::CMS2::ServiceObservability`，不得改写为 `ALIYUN::CMS::ServiceObservability` 或与其他资源混用。本节约束仅适用于该资源本身，不据此删除或改写其他非目标资源；工作空间管理等其他资源类型未在本页核实，需要时查询目标官方 schema。

属性均为 `Properties` 下的平铺字符串字段，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`，无嵌套配置对象。注意区分三个同名 `Type` 的层级：资源类型声明位于 `Resources.<逻辑ID>.Type`，本资源的属性位于 `Resources.<逻辑ID>.Properties.Type`，参数类型（如 `String`）位于 `Parameters.<参数名>.Type`，三者不得混淆：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Type` | string | 是 | 服务可观测性类型；`AllowedValues: apm, rum`。字面量取值（含传入该属性的参数默认值）必须在这两个值之内；经无默认值参数传入时由调用方保证取值合法，交付中说明。`apm`/`rum` 的具体语义以官方文档为准，不得凭缩写推断 |
| `Workspace` | string | 是 | 服务可观测性的工作空间（workspace）。离线摘要未给出长度、字符模式或存在性约束，不得套用 `ALIYUN::CMS::Namespace` 的 `AllowedPattern`，也不得凭字段名推断格式；需要确认时查询官方 schema，取值由调用方提供 |

两个属性按离线摘要均为必填，属于必须补充的范围，即使用户未逐一提及也须补齐；其他部署模式的条件必选项与其他可选属性以对应官方资源定义为准，未列出的可选属性不主动补齐。

输入与参数约束：

- `Type`、`Workspace` 均为 string 属性，经参数传入时声明 `"Type": "String"` 的参数并以 `{"Ref": "<参数名>"}` 引用；所有参数由调用方提供时不添加 `Default`。
- 参数的 `AssociationProperty`、`AssociationPropertyMetadata`、`NoEcho` 等元数据位于 `Parameters` 下对应参数定义内，只按用户明确指定的字段和值填写；用户未要求时不主动给参数添加 `AllowedValues` 等约束。

`Fn::GetAtt` 可用输出属性：仅 `Workspace`（离线摘要核实的唯一输出属性）。`Ref` 该资源的返回值语义离线材料未给出，不得断言具体返回内容；用户明确指定以 `{"Ref": "<逻辑ID>"}` 作为输出表达式时按「引用与命名通用规则」逐字照办（如下文完整示例），用户未指定引用写法而需要工作空间名称时优先使用已核实的 `{"Fn::GetAtt": ["<逻辑ID>", "Workspace"]}`。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms2-serviceobservability

### 完整示例：创建单个服务可观测性实例（参数全部由调用方提供）

适用场景：无条件创建一个服务可观测性实例并导出资源引用的最小模板。唯一资源逻辑 ID 为 `Primary`，显式给出 `Properties`，两个必填属性全部经 `Ref` 引用已声明的 `String` 参数：`Type` 引用 `PrimaryType`，`Workspace` 引用 `PrimaryWorkspace`。所有参数不设默认值，取值由调用方在部署时提供（`Type` 的实际取值须在 `apm`、`rum` 之内）。输出 `PrimaryResult` 按本例逐字指定的表达式 `{"Ref": "Primary"}` 导出。本例不添加任何未要求的资源、属性、输出或条件；示例中的逻辑 ID、参数名与输出名为本例逐字指定的命名，仅在本例中照用，其他任务须逐字采用用户指定的命名，不得以本例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryType": { "Type": "String" },
    "PrimaryWorkspace": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CMS2::ServiceObservability",
      "Properties": {
        "Type": { "Ref": "PrimaryType" },
        "Workspace": { "Ref": "PrimaryWorkspace" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Label": "服务可观测性实例",
      "Value": { "Ref": "Primary" }
    }
  }
}
```

示例说明与适用条件：

- `PrimaryType`、`PrimaryWorkspace` 为 `String` 参数，分别经 `Ref` 传入必填属性 `Type`、`Workspace`；两个必填属性缺一即不满足约束。参数无默认值，`Type` 取值须在 `apm`、`rum` 之内，由调用方保证并在交付中说明；本例按题面未给参数添加 `AllowedValues` 或其他元数据。
- 输出 `PrimaryResult` 的 `Value` 为 `{"Ref": "Primary"}`，这是本例逐字指定的引用写法，`Ref` 指向已声明资源属于合法目标；该资源 `Ref` 的返回值语义离线材料未给出，本例不断言其具体返回内容。输出按本页约定定义 `Label`（`Label` 为输出元数据，不新增资源、属性或输出）。
- 本例仅使用上述资源、属性与输出，适用于只创建一个服务可观测性实例的场景；该最小资源选择不得推广为产品全局限制，也不得据此在修改既有模板时删除其他非目标资源。用户要求条件控制时按下文局部片段或「条件控制与输出引用（最小局部片段）」章节叠加，不改变本例的字段与引用核对方式。

### 最小条件控制与输出引用（局部片段）

适用于用户明确要求按环境或开关控制是否创建该资源的场景；用户未要求时不主动添加 `Conditions` 或 `Condition`。下面是局部片段而非完整模板，尖括号内容均为占位符，实际生成时必须替换为已声明的参数、资源并逐字采用用户指定的命名与给定的取值，不构成命名建议：

```json
{
  "Parameters": {
    "<环境参数>": { "Type": "String" },
    "<类型参数>": { "Type": "String" },
    "<工作空间参数>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<启用取值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::CMS2::ServiceObservability",
      "Condition": "<条件名>",
      "Properties": {
        "Type": { "Ref": "<类型参数>" },
        "Workspace": { "Ref": "<工作空间参数>" }
      }
    }
  },
  "Outputs": {
    "<输出ID>": {
      "Condition": "<条件名>",
      "Label": "<输出标签>",
      "Value": { "Ref": "<资源逻辑ID>" }
    }
  }
}
```

- 挂 `Condition` 不豁免必填属性：`Type`、`Workspace` 仍须全部经 `Ref` 引用已声明的 `String` 参数；条件只控制是否创建与导出，不改变必填性与取值约束。
- 输出以 `Ref` 引用挂条件的资源时，为该输出挂同一条件，避免条件为假时输出引用未创建的资源；改用 `Fn::GetAtt` 导出时只能使用该资源已核实的 `Workspace` 输出属性，同样为输出挂同一条件。
- `Fn::Equals` 的函数与操作数顺序、条件命名规则、环境参数 `AllowedValues` 均按用户指定逐字落实；通用写法与核对面见「条件控制与输出引用（最小局部片段）」章节，本片段不重复其全部规则。

### 按环境取值条件化创建与导出（CMS2 最小局部片段）

适用条件：用户明确要求以必填 `String` 环境参数在多个给定取值中选择环境、为每个取值各声明一个条件，并仅按所选环境的条件创建 `ALIYUN::CMS2::ServiceObservability` 与导出输出时使用；用户未要求时不主动添加 `Conditions` 或 `Condition`。本片段为局部示意而非完整模板，尖括号内容均为占位符，实际生成时逐字采用用户指定的参数名、条件名、资源逻辑 ID、输出名、取值与顺序，不构成命名建议：

```json
{
  "Parameters": {
    "<环境参数>": { "Type": "String", "AllowedValues": ["<取值一>", "<取值二>"] },
    "<类型参数>": { "Type": "String" },
    "<工作空间参数>": { "Type": "String" }
  },
  "Conditions": {
    "<条件一>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<取值一>"] },
    "<条件二>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<取值二>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::CMS2::ServiceObservability",
      "Condition": "<条件一>",
      "Properties": {
        "Type": { "Ref": "<类型参数>" },
        "Workspace": { "Ref": "<工作空间参数>" }
      }
    }
  },
  "Outputs": {
    "<输出ID>": {
      "Condition": "<条件一>",
      "Label": "<输出标签>",
      "Value": { "Ref": "<资源逻辑ID>" }
    }
  }
}
```

- 环境参数必填时不写 `Default`；`AllowedValues` 按用户给定顺序逐字写入，与 `Type` 同级位于 `Parameters` 下该参数定义内。每个取值各对应一个条件：`Fn::Equals` 第一个操作数为 `{"Ref": "<环境参数>"}`、第二个为对应取值字面量，函数与操作数顺序按用户指定逐项核对；即使某条件（如本例 `<条件二>`）未被任何资源或输出引用，也须逐项写入 `Conditions`，条件名按用户给定命名规则逐字生成，不得省略、改名或合并。
- 资源与输出挂同一所选环境条件（本例 `<条件一>`），条件为假时资源不创建、输出不导出；输出以 `{"Ref": "<资源逻辑ID>"}` 引用挂条件资源时按用户指定逐字照办并挂同一条件，改用 `Fn::GetAtt` 时仅可使用该资源已核实的 `Workspace` 输出属性，同样挂同一条件，避免条件为假时输出引用未创建的资源。
- 条件不豁免必填属性：`Type`、`Workspace` 仍须全部经 `Ref` 引用已声明的 `String` 参数，`Type` 取值仍须在 `apm`、`rum` 之内（经无默认值参数传入时由调用方保证并在交付中说明）。本片段只补齐本资源两个必填属性，不主动添加其他可选属性；通用条件写法与其余核对面见「条件控制与输出引用（最小局部片段）」章节与「离线校验清单」，不在此重复。

## 条件控制与输出引用（最小局部片段）

适用于用户明确要求按环境或开关差异化部署的场景，对本页各资源类型通用；用户未要求时不主动添加 `Conditions` 或 `Condition`。下面是局部片段而非完整模板，尖括号内容均为占位符，实际生成时必须替换为已声明的参数、资源并逐字采用用户指定的命名与给定的取值，不构成命名建议：

```json
{
  "Parameters": {
    "<环境参数>": { "Type": "String" },
    "<属性参数>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<启用取值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "<资源类型>",
      "Condition": "<条件名>",
      "Properties": {
        "<必填属性>": { "Ref": "<属性参数>" }
      }
    }
  },
  "Outputs": {
    "<输出ID>": {
      "Condition": "<条件名>",
      "Label": "<输出标签>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "<该资源的已核实输出属性>"] }
    }
  }
}
```

- 条件必须先在 `Conditions` 中定义，资源与输出的 `Condition` 才能引用该条件名；`Fn::Equals` 的两个操作数按用户指定的函数与顺序逐字书写并逐项核对，常见为第一个操作数 `{"Ref": "<已声明参数>"}`、第二个为环境字面量；用户明确给定取值枚举时，环境参数用 `AllowedValues` 按用户给定顺序写入。
- 用户要求为每个取值各声明一个条件时，即使某条件未被任何资源或输出引用，也须逐项写入 `Conditions` 并核对指定的函数与操作数顺序。
- 用户要求环境参数必填时，该参数不写 `Default`，取值由调用方在部署时提供；`AllowedValues` 与 `Type` 同级，位于 `Parameters` 下该参数定义内。用户给定条件命名规则（如固定前缀加环境值首字母大写形式）时，为每个环境值按该规则生成条件名并逐字核对，不得自行改名、添加后缀或合并条件。
- 条件为假时对应资源不创建、对应输出不导出；输出引用了挂条件的资源时，为该输出挂同一条件，避免条件为假时输出引用未创建的资源。
- 输出以 `Ref` 引用挂条件的资源时同理（如 `ALIYUN::CMS2::ServiceObservability` 按用户要求以 `Ref` 导出的写法）：为该输出挂同一条件，避免条件为假时输出引用未创建的资源；`Ref` 的合法目标集合不变，仍为已声明资源、已声明参数或支持的 ROS 伪参数。
- 条件不改变引用目标规则：输出的 `Fn::GetAtt` 只能指向同模板已声明资源的已核实输出属性（如 `ALIYUN::CMS::Contact` 的 `ContactName`、`ALIYUN::CMS::Namespace` 的 `Namespace`），不得指向参数或伪参数；`Ref` 与 `Fn::GetAtt` 的合法目标集合见「引用与命名通用规则」。
- 挂 `Condition` 不豁免必填属性：以 `ALIYUN::CMS::Contact` 套用本片段时，`Channels`、`ContactName`、`Describe` 三个必填属性仍须全部经 `Ref` 引用已声明参数（`Channels` 用 `Json` 参数承载，用户要求取值不回显时在该参数定义内写 `NoEcho: true`），输出仍只使用该资源已核实的 `ContactName` 输出属性并挂同一条件；条件只控制是否创建与导出，不改变必填性。本片段为局部示意，不构成完整模板，实际生成时按用户指定的命名、条件与取值逐字落实。

### 多取值环境选择的最小条件控制片段

适用条件：用户明确要求按环境取值差异化部署、为每个取值各声明一个条件，并按所选环境条件化创建资源与导出输出时使用；用户未要求时不主动添加 `Conditions` 或 `Condition`。本片段为局部示意而非完整模板，尖括号内容均为占位符，实际生成时逐字采用用户指定的参数名、条件名、资源逻辑 ID、输出名、取值与顺序，不构成命名建议：

```json
{
  "Parameters": {
    "<环境参数>": { "Type": "String", "AllowedValues": ["<取值一>", "<取值二>"] },
    "<属性参数>": { "Type": "String" }
  },
  "Conditions": {
    "<条件一>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<取值一>"] },
    "<条件二>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<取值二>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "<资源类型>",
      "Condition": "<条件一>",
      "Properties": {
        "<必填属性>": { "Ref": "<属性参数>" }
      }
    }
  },
  "Outputs": {
    "<输出ID>": {
      "Condition": "<条件一>",
      "Label": "<输出标签>",
      "Value": { "Ref": "<资源逻辑ID>" }
    }
  }
}
```

- 环境参数必填时不写 `Default`；`AllowedValues` 按用户给定顺序逐字写入，与 `Type` 同级位于该参数定义内。每个取值各对应一个条件：`Fn::Equals` 第一个操作数为 `{"Ref": "<环境参数>"}`、第二个为对应取值字面量，函数与操作数顺序按用户指定逐项核对。
- 用户要求为每个取值各声明一个条件时，即使某条件（如本例 `<条件二>`）未被任何资源或输出引用，也须逐项写入 `Conditions`，不得省略、改名或合并；条件名按用户给定命名规则逐字生成。
- 资源与输出挂同一条件（本例 `<条件一>`），输出以 `Ref` 引用挂条件资源时挂同一条件，避免条件为假时引用未创建资源；改用 `Fn::GetAtt` 时仅用该资源已核实输出属性并挂同一条件。条件不豁免必填属性，`<必填属性>` 仍按对应资源约束经 `Ref` 引用已声明参数（list/map 用 `Json` 参数承载）；其余核对面见上方通用片段与「离线校验清单」。

## 引用与命名通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名、输出名同样逐字保留。
- 引用写法优先级：用户明确指定了 `Ref`、`Fn::GetAtt` 或具体引用目标（包括以 `Ref` 引用已声明资源作为输出）时，必须逐字照办，按用户约束逐项输出并核对交付模板中的表达式；即使本页示例或推荐使用另一种有效写法，也不得替代用户的明确要求。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（如 `ALIYUN::StackId`，完整列表以官方文档为准）；不得引用未声明的目标。
- `Fn::GetAtt` 的合法目标：只能获取已声明资源（含数据源）的合法属性，形式为 `["资源逻辑ID", "属性名"]`，属性名必须在该资源的输出属性列表内；参数与伪参数不能作为被取属性的资源。
- 两个运算符的合法目标集合不同，不得混用或合并为同一组目标表述。
- 两类资源的 `Ref` 返回值语义离线材料均未给出，不得凭字段名或示例用法断言其返回值，需要时查询官方 schema/文档确认；用户未指定引用写法而需要命名空间名称时，优先使用已核实的 `Fn::GetAtt` `Namespace` 属性；用户明确要求其他合法写法时按用户要求输出。
- 属性补齐：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；`Description`、`Specification`、`RefreshOptions` 均为可选，用户未要求时不写入。可选能力可按需介绍并说明启用条件（如指定存储规格时 `Specification` 必须取 AllowedValues 之一）。
- 用户以文字明确指定的模式、版本或规格必须落实到对应 ROS 属性，即使与服务默认值一致也显式写入。
- 不得凭字段名或 API/SDK 参数推断 ROS 属性层级；嵌套字段须核对所属资源与完整属性路径，区分 Properties、配置对象与列表项。任务必需但未确认的字段应查询目标官方 schema，无法确认则在交付中说明。
- 改动范围：本页资源类型约束仅适用于 `ALIYUN::CMS::Namespace` 与 `DATASOURCE::CMS::Namespace`；修改既有模板时不得据此删除或改写其他非目标资源，用户未授权改动的部分必须保留；具体场景的选择不得推广为产品的全局限制。
- 改动范围补充：`ALIYUN::CMS::Contact` 的字段与输出约束同样仅适用于该资源本身；上一条对命名空间两类资源的范围限定继续有效，三者均不得作为删除或改写其他非目标资源的依据。
- 改动范围再补充：`ALIYUN::CMS::MetricRuleTargets` 的字段、列表长度与输出约束同样仅适用于该资源本身；上两条对命名空间两类资源与 `ALIYUN::CMS::Contact` 的范围限定继续有效，四者均不得作为删除或改写其他非目标资源的依据。
- 改动范围补充（CMS2）：`ALIYUN::CMS2::ServiceObservability` 的字段与输出约束同样仅适用于该资源本身；上几条对命名空间两类资源、`ALIYUN::CMS::Contact` 与 `ALIYUN::CMS::MetricRuleTargets` 的范围限定继续有效，五者均不得作为删除或改写其他非目标资源的依据。`CMS2` 与 `CMS` 是不同的资源类型命名空间，不得互相改写类型名。
- 列表型属性的承载与校验：`Targets` 这类 list 属性用 `Json` 参数承载并以 `Ref` 引用，`Length` 的 `Min`/`Max` 约束作用于列表项数量，取值参数化时由调用方保证；不得把列表长度约束误当作字符串长度限制，也不得把列表项内部字段提升为 `Properties` 下的平铺属性。

## 离线校验清单

- 模板可解析为合法 JSON/YAML；`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 资源类型拼写正确：`ALIYUN::CMS::Namespace`、`DATASOURCE::CMS::Namespace`；必填属性 `Namespace` 存在。
- 涉及 `ALIYUN::CMS::Contact` 时：类型拼写正确；必填属性 `Channels`、`ContactName`、`Describe` 齐全；`Channels` 为 map（Json）结构，经参数传入时参数 `Type` 为 `Json`；用户要求 `NoEcho: true` 时该元数据位于 `Parameters` 下对应参数定义内；对该资源的 `Fn::GetAtt` 仅使用已核实的 `ContactName` 输出属性。
- 涉及 `ALIYUN::CMS::MetricRuleTargets` 时：类型拼写正确；必填属性 `RuleId`、`Targets` 齐全且显式写在 `Properties` 下；`Targets` 为 list，字面量或可静态确定的列表长度在 1–5 项内（`Length: Min 1, Max 5`；经无默认值的 `Json` 参数传入时长度由调用方保证，交付中说明）；经参数传入时参数 `Type` 为 `Json` 并按用户指定核对引用写法（本页示例为 `Json` 参数经 `Ref` 引用）；用户要求 `NoEcho: true` 时该元数据位于 `Parameters` 下对应参数定义内；对该资源的 `Fn::GetAtt` 仅使用已核实的 `Arns`、`Ids` 输出属性。
- 涉及 `ALIYUN::CMS2::ServiceObservability` 时：类型拼写正确（`CMS2` 前缀不得写成 `CMS`）；必填属性 `Type`、`Workspace` 齐全且显式写在 `Properties` 下，均为 string（经参数传入时用 `String` 参数并以 `Ref` 引用）；`Type` 的字面量取值（含传入该属性的参数默认值）在 `apm`、`rum` 之内，经无默认值参数传入时由调用方保证并在交付中说明；对该资源的 `Fn::GetAtt` 仅使用已核实的 `Workspace` 输出属性；用户指定以 `{"Ref": "<逻辑ID>"}` 导出时逐字核对输出表达式，不得替换为其他写法。
- `ALIYUN::CMS::Namespace` 的 `Namespace` 属性字面量取值（含传入该属性的参数默认值）匹配 `^[-a-z0-9]+$`；该模式约束仅适用于创建资源，数据源的 `Namespace` 在离线摘要中未列出 `AllowedPattern`，不得对 `DATASOURCE::CMS::Namespace` 的查询名称套用此项检查。已给出的 `Specification` / `RefreshOptions` 取值在各自 AllowedValues 内。
- 所有 `Ref` / `Fn::GetAtt` 目标均已声明且合法，`Fn::GetAtt` 属性名在对应资源输出属性列表内。
- 数据源对同栈创建资源的依赖已通过内在引用或 `DependsOn` 表达，引用依赖一致。
- 使用条件时，`Condition` 引用的条件名已在 `Conditions` 中定义，条件表达式引用的参数已声明。
- 挂 `Condition` 的资源仍须满足其全部必填属性（如 `ALIYUN::CMS::Contact` 的 `Channels`、`ContactName`、`Describe`）；条件不豁免必填项，也不改变引用目标规则。
- 用户要求为每个取值各声明一个条件时，即使某条件未被任何资源或输出引用，也须逐项写入 `Conditions`，并按用户指定核对条件函数与操作数顺序。
- 用户要求必填的参数未声明 `Default`；给定 `AllowedValues` 时其取值与顺序逐项核对；用户给定条件命名规则时，每个条件名按该规则逐字生成。
- 输出可导出且引用目标存在，均定义 `Label`；用户指定的命名、引用表达式与要求保留的内容逐项核对。
- 在既有模板上新增资源或改动指定表达式时，未授权改动的资源、参数、条件与输出逐项保持原字段与原取值（含 `Type`、`NoEcho`、`AllowedValues`、`Condition` 与既有引用表达式），不得顺带重命名、补齐可选默认值或删除非目标条目。
- 以上均为离线静态检查，不构成对云端执行结果的验证；云端 `ValidateTemplate` 不可用时，只声明完成离线校验。

## 官方来源

- `ALIYUN::CMS::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace
- `DATASOURCE::CMS::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace
- `ALIYUN::CMS::Contact`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-contact#concept-2517124
- `ALIYUN::CMS::MetricRuleTargets`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-metricruletargets#concept-1936923
- `ALIYUN::CMS2::ServiceObservability`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms2-serviceobservability
- 字段约束另经离线 ROS 资源目录与 GetResourceType 属性摘要核对；摘要截断处已在正文标注，需查询上述官方文档或 `GetResourceType` 确认。
- 通用模板约定：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
