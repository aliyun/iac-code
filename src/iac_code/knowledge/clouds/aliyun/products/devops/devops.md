# 云效 DEVOPS ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/devops/devops.md`。

适用范围：在阿里云 ROS 模板中编排云效 DEVOPS 资源（`ALIYUN::DEVOPS::Pipeline`、`ALIYUN::DEVOPS::HostGroup`）的模板生成与离线校验，覆盖资源用途、必填/可选属性、依赖与引用方式、条件约束与可导出输出。字段、类型、枚举与输出属性逐项依据官方 ROS 资源文档的离线核实摘要（`GetResourceType`，见文末官方来源）；摘要未覆盖的字段与版本差异以目标官方 schema 为准。本页仅支撑模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康已验证。

本页同时覆盖变量组资源 `ALIYUN::DEVOPS::VariableGroup`（字段、约束与完整示例见下文），其必填属性与输出 `VariableGroupId` 依据同一离线官方 `GetResourceType` 摘要核实（见文末官方来源）。上文与下文中“两类资源”的表述特指 `Pipeline` 与 `HostGroup` 的既有主机部署编排场景；各资源类型的约束按类型逐一适用，不因新增覆盖而互相推广，核实口径不变。

本页另覆盖流水线关联资源 `ALIYUN::DEVOPS::PipelineRelations`（为已有流水线建立关联关系，字段、约束与完整示例见下文「ALIYUN::DEVOPS::PipelineRelations」），其必填属性、枚举与输出情况依据同一离线官方 `GetResourceType` 摘要核实（见文末官方来源）；该摘要的可用输出属性列表为空，输出写法以资源字段章节的说明为准。上文与下文中“两类资源”“三类资源”的表述为既有场景的历史表述；本页现覆盖 `Pipeline`、`HostGroup`、`VariableGroup`、`PipelineRelations` 四类资源，各类型的字段与约束仅约束该类型自身，按类型逐一适用，不互相推广，核实口径不变。

## 导航

- 通用 ROS 模板写法（常用函数、`DependsOn`、条件部署、Outputs Label 等）：`knowledge://clouds/aliyun/products/ros/ros-template.md`
- 模板参数元数据规范（`AssociationProperty`、Label、参数分组）：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
- 流水线关联（把已有变量组关联到指定流水线）：见下文「资源字段」中的 `ALIYUN::DEVOPS::PipelineRelations`，含必填属性、当前支持范围与完整 ROS JSON 示例。
- 快速定位：资源概览与关系 → 资源字段 → 典型场景 → 引用、命名与条件规则 → 模板编写通用约束 → 查询顺序与重试 → 必要校验 → 官方来源

## 资源概览与关系

| 资源类型 | 用途 | 必填属性（`Properties` 下） | `Fn::GetAtt` 可用输出 |
| --- | --- | --- | --- |
| `ALIYUN::DEVOPS::Pipeline` | 创建云效流水线 | `Content`、`Name`、`OrganizationId` | `PipelineId` |
| `ALIYUN::DEVOPS::HostGroup` | 创建云效主机组（部署目标主机集合），供流水线主机部署使用 | `Name`、`OrganizationId`、`ServiceConnectionId` | `HostGroupId` |
| `ALIYUN::DEVOPS::VariableGroup` | 创建云效变量组，集中管理一组变量（变量信息集合） | `Name`、`OrganizationId`、`Variables` | `VariableGroupId` |
| `ALIYUN::DEVOPS::PipelineRelations` | 为已有云效流水线建立关联关系（当前仅支持关联变量组） | `OrganizationId`、`PipelineId`、`RelObjectIds`、`RelObjectType` | 离线摘要未列出，使用前查官方 schema（见下文该资源说明） |

- 两类资源同属一个云效企业：`OrganizationId` 为企业 ID（string），可从云效访问链接中获取；同一模板中声明两者时应指向同一企业，可引用同一参数。
- 已核实的 `Pipeline` 属性中没有直接指向主机组 ID 的属性；“构建后主机部署”的编排写在 `Content` 的 YAML 文本内（云效流水线语法）或云效侧，不得臆造 ROS 层面的跨资源属性引用。
- `ServiceConnectionId` 需由调用方提供已有服务连接；离线资源目录未覆盖创建服务连接的资源类型，如需创建应先查询官方 ROS 资源目录。
- `PipelineId`、`HostGroupId` 可经 `Fn::GetAtt` 写入 `Outputs` 导出，或作为其他已声明资源的输入（须符合目标资源自身 schema 的属性路径与类型）。
- `ALIYUN::DEVOPS::VariableGroup` 与上述资源同属一个云效企业：`OrganizationId` 含义一致（string，企业 ID，可从云效访问链接中获取），同一模板中可引用同一企业 ID 参数；其输出 `VariableGroupId` 同样可经 `Fn::GetAtt` 导出，或作为其他已声明资源的输入（须符合目标资源自身 schema 的属性路径与类型）。已核实的 `Pipeline` 属性中没有直接指向变量组 ID 的属性，变量组与流水线在云效侧的关联/消费方式（如流水线 YAML）离线材料未核实，使用前必须查云效官方文档，不得臆造 ROS 层面的跨资源属性引用。
- `ALIYUN::DEVOPS::PipelineRelations` 与上述资源同属一个云效企业：`OrganizationId` 含义一致（string，企业 ID，可从云效访问链接中获取），同一模板中可引用同一企业 ID 参数。它是在 ROS 层为流水线建立关联关系的资源：`PipelineId`（number）指向目标流水线，`RelObjectIds`（list）当前仅支持变量组 ID，`RelObjectType`（string）当前仅支持 `VARIABLE_GROUP`。上一条中“变量组与流水线在云效侧的关联/消费方式未核实”仅指流水线 YAML 内部的消费方式（见下文该资源说明）；ROS 层的关联由本资源承担，补足了 `Pipeline` 已核实属性无法直接指向变量组的空缺，“已核实的 `Pipeline` 属性中没有直接指向变量组 ID 的属性”的结论仍成立，仍不得在 `Pipeline` 已核实属性之外臆造跨资源属性引用。
- 在同一模板中新建流水线、变量组并建立关联时：`PipelineId` 可由调用方经 `Number` 参数提供，或经 `{"Fn::GetAtt": ["<流水线逻辑ID>", "PipelineId"]}` 取自同模板已声明的 `ALIYUN::DEVOPS::Pipeline`（形成隐式创建依赖，最终值须为数字）；`RelObjectIds` 可经 `Json` 参数由调用方提供已有变量组 ID。把新建 `ALIYUN::DEVOPS::VariableGroup` 的 `VariableGroupId` 经函数组合进 `RelObjectIds` 列表项的写法离线材料未核实，使用前先查官方 ROS 模板语法与该资源 schema（详见下文该资源字段章节）。占位符 ID 一律替换为用户指定名称，不得原样交付。

## 资源字段

### ALIYUN::DEVOPS::Pipeline

流水线定义（含构建、部署等阶段）以 YAML 文本形式写在 `Content` 中。属性均位于 `Properties` 下，无嵌套配置对象：

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.Content` | string | 是 | YAML 格式的流水线描述。是字符串属性，不是 ROS 嵌套对象，不要拆成 map/list 结构；可为 YAML 字符串字面量或经 `Ref` 引用 String 参数传入。其内部 YAML 结构属于云效流水线语法，不得据此推断 ROS 层级 |
| `Properties.Name` | string | 是 | 流水线名称 |
| `Properties.OrganizationId` | string | 是 | 企业 ID（enterprise id），可从云效访问链接中获取 |

- 可用输出属性：`PipelineId`，用 `Fn::GetAtt` 获取。
- 离线摘要未列出其他可选属性，也未提供 `Ref` 返回值；需要时先查官方 schema，不得臆造。
- `Content` 内部的阶段/任务语法未在本页核实，写入前必须核对云效流水线 YAML 官方文档，本页不提供固定 YAML 结构。
- 官方文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline

### ALIYUN::DEVOPS::HostGroup

必填属性：

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.Name` | string | 主机组名称 |
| `Properties.OrganizationId` | string | 企业 ID，含义同 `Pipeline` |
| `Properties.ServiceConnectionId` | integer | 服务连接 ID。注意是整数，不要写成字符串；经参数传入时确保最终解析为整数（如使用 Number 类型参数） |

可选属性（仅在用户要求或条件需要时写入，不主动补默认值）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.AliyunRegion` | string | 阿里云地域 |
| `Properties.EcsLabelKey` | string | ECS 标签键（按标签筛选主机时与 `EcsLabelValue` 配合使用） |
| `Properties.EcsLabelValue` | string | ECS 标签值 |
| `Properties.EcsType` | string | ECS 类型，当前仅支持 `ECS_ALIYUN` |
| `Properties.EnvId` | string | 环境 ID |
| `Properties.MachineInfos` | list | 机器信息列表，位于 `Properties` 下；列表项结构离线摘要未给出，使用前必须查官方 schema，不得凭 ECS API/SDK 参数推断列表项字段 |
| `Properties.TagIds` | list | 标签 ID 列表，长度约束 Min 0 / Max 10 |
| `Properties.Type` | string | 主机组类型，当前仅支持 `ECS` |

- 可用输出属性：`HostGroupId`，用 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}` 获取；离线摘要未提供 `Ref` 返回值。
- 易错点：`ServiceConnectionId` 的资源 schema 类型为 integer，用 `Number` 参数传值时取值必须为整数，不能因参数类型是 `Number` 就传入小数。
- `EcsType`、`Type` 的“当前仅支持”枚举为当前文档记载，可能随版本变化，交付前如有疑问以官方 schema 为准。
- 官方文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup

### ALIYUN::DEVOPS::VariableGroup

变量组用于集中管理一组变量（变量信息集合）。属性均位于 `Properties` 下，无已核实的嵌套配置对象：

必填属性：

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.Name` | string | 是 | 变量组名称 |
| `Properties.OrganizationId` | string | 是 | 企业 ID（enterprise id），可从云效访问链接中获取，含义同 `Pipeline` |
| `Properties.Variables` | list | 是 | 变量信息列表，位于 `Properties` 下；可整体经 `Ref` 引用 `Json` 类型参数由调用方提供，最终解析值须为列表（JSON 数组）。列表项结构离线摘要未给出，写入具体列表项前必须查官方 schema，不得凭 API/SDK 参数推断列表项字段 |

可选属性（仅在用户要求或条件需要时写入，不主动补默认值）：

| 属性路径 | 类型 | 说明 |
| --- | --- | --- |
| `Properties.Description` | string | 变量组描述 |

- 可用输出属性：`VariableGroupId`，用 `{"Fn::GetAtt": ["<变量组逻辑ID>", "VariableGroupId"]}` 获取；离线摘要未提供 `Ref` 返回值，需要时先查官方 schema。
- 变量组可能承载敏感变量值：用户要求取值不回显时，在承载 `Variables` 的参数定义内写 `"NoEcho": true`；这是 `Parameters` 下对应参数定义内的参数级元数据，不写在资源 `Properties` 下，用户未要求时不主动添加，确切行为以官方 ROS 模板参数语法为准。
- 官方文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-variablegroup

#### 完整示例：创建变量组并导出其 ID

以下为满足公开基础需求的完整原生 ROS JSON 模板：仅声明一个 `ALIYUN::DEVOPS::VariableGroup`，逻辑 ID 为 `Primary`；`Name` 引用 String 参数 `PrimaryName`，`OrganizationId` 引用 String 参数 `PrimaryOrganizationId`，`Variables` 引用 Json 参数 `PrimaryVariables`（`NoEcho` 为 `true`）；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "VariableGroupId"]}`。所有参数由调用方提供，均不设默认值；未要求的可选属性（如 `Description`）不写入。适用于只需创建一个变量组并导出其 ID、不需要条件控制的场景，仅覆盖模板生成与离线校验。本例的逻辑 ID、参数名与输出名仅在本公开示例内逐字使用，不构成其他场景的命名要求；业务模板仍以用户指定名称为准。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryName": {
      "Type": "String"
    },
    "PrimaryOrganizationId": {
      "Type": "String"
    },
    "PrimaryVariables": {
      "Type": "Json",
      "NoEcho": true
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::DEVOPS::VariableGroup",
      "Properties": {
        "Name": {"Ref": "PrimaryName"},
        "OrganizationId": {"Ref": "PrimaryOrganizationId"},
        "Variables": {"Ref": "PrimaryVariables"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "VariableGroupId"]}
    }
  }
}
```

- 输入说明：`PrimaryName`、`PrimaryOrganizationId` 为 `String` 参数，分别经 `Ref` 写入 `Properties.Name`、`Properties.OrganizationId`；`PrimaryVariables` 为 `Json` 参数并按要求标注 `"NoEcho": true`，经 `Ref` 写入 `Properties.Variables`，调用方提供的取值须解析为列表（JSON 数组），列表项字段以官方 schema 为准，本页不臆造。
- 每个资源的 `Properties` 均显式写出；仅使用上述指定的资源、属性与输出，不添加条件、其他资源或额外输出。
- 条件控制（本例未启用）：若要求按选择参数选择性创建该变量组，按「引用、命名与条件规则」中的最小条件控制与输出引用写法，在 `Conditions` 中定义条件，资源条目与导出 `VariableGroupId` 的输出条目挂同一 `Condition`；条件不成立时资源不创建，带同一条件的输出也不求值。

### ALIYUN::DEVOPS::PipelineRelations

流水线关联资源：为一条已存在的云效流水线建立关联关系，把被关联资源挂到该流水线上。典型场景：企业已用 `ALIYUN::DEVOPS::VariableGroup` 集中维护变量，需要把指定变量组关联到某条流水线以便统一复用变量时，在 ROS 模板中声明本资源即可声明式建立关联，替代在云效控制台逐条手工绑定，而不是修改 `Pipeline` 的已核实属性或在流水线 YAML 中臆造 ROS 引用。本资源只表达关联关系，不创建流水线或变量组本身：`PipelineId` 与 `RelObjectIds` 指向的对象须已存在，或由同一模板中其他已声明资源经引用先行创建。离线官方摘要记载当前仅支持关联变量组（`VARIABLE_GROUP`）；本场景不构成产品的全局限制。

必填属性（离线摘要未列出可选属性，需要时先查官方 schema）。属性均位于 `Properties` 下，无已核实的嵌套配置对象：

| 属性路径 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Properties.OrganizationId` | string | 是 | 企业 ID（enterprise id），可从云效访问链接中获取，含义同 `Pipeline`，应指向目标流水线所属企业 |
| `Properties.PipelineId` | number | 是 | 流水线 ID，可从流水线链接中获取。类型是 number，不要写成字符串；经参数传入时使用 `Number` 类型参数并确保最终解析为数字；也可经 `Fn::GetAtt` 取同模板已声明 `Pipeline` 的 `PipelineId`（形成隐式创建依赖） |
| `Properties.RelObjectIds` | list | 是 | 被关联资源的 ID 列表，位于 `Properties` 下；当前仅支持变量组 ID。可整体经 `Ref` 引用 `Json` 类型参数由调用方提供，最终解析值须为列表（JSON 数组）；写成列表字面量并以内嵌函数取值的写法离线材料未核实（见下方“依赖与顺序”条目）。列表元素类型与结构细节离线摘要未给出，写入具体元素前必须查官方 schema，不得凭 API/SDK 参数推断 |
| `Properties.RelObjectType` | string | 是 | 被关联资源类型。文档记载的合法枚举为 `VARIABLE_GROUP`、`OOS_APP_ID`，但当前仅支持 `VARIABLE_GROUP`；取值须与 `RelObjectIds` 中的 ID 类型对应（当前即变量组 ID），由调用方按枚举提供，不在模板内写死或补默认值 |

- 输出：离线官方摘要的“可用输出属性”列表为空，未列出该资源任何可用的 `Fn::GetAtt` 属性名，也未记载 `Ref` 返回值的具体语义，不得臆造可导出属性或从其他资源借用属性名。`Ref` 指向该已声明资源本身是合法的 ROS 引用（见「引用、命名与条件规则」）；用户明确指定输出表达式（如 `{"Ref": "<本资源逻辑ID>"}`）时按指定逐项落实，下方公开示例即按题面要求以 `Ref` 本资源导出。业务模板需要其他输出表达式时，先查官方 schema 确认。
- 依赖与顺序：`PipelineId` 指向的流水线与 `RelObjectIds` 中的变量组必须先存在。同模板内创建流水线时，标量属性 `Properties.PipelineId` 可用 `{"Fn::GetAtt": ["<流水线逻辑ID>", "PipelineId"]}` 取值并形成隐式创建依赖，最终值须为数字；把新建变量组的 `VariableGroupId`（`{"Fn::GetAtt": ["<变量组逻辑ID>", "VariableGroupId"]}`）组合进 `Properties.RelObjectIds` 列表项的函数写法离线材料未核实，使用前先查官方 ROS 模板语法与该资源 schema，未确认时由调用方在 `Json` 参数值中提供已有变量组 ID。`DependsOn` 只声明创建顺序，不会自动填充 ID。占位符须替换为用户指定名称，不得原样交付。
- 版本敏感：`RelObjectIds` 的“仅支持变量组 ID”与 `RelObjectType` 的“当前仅支持 `VARIABLE_GROUP`”均为当前文档记载，可能随版本变化，交付前如有疑问以官方 schema（`GetResourceType`）为准；`OOS_APP_ID` 虽在枚举中列出，当前不支持，未经核实不得使用，也不得据此推断其他关联类型可用，不把当前范围推广为产品永久限制。
- 取值不回显：用户要求被关联资源 ID 取值不回显时，在承载 `RelObjectIds` 的 `Json` 参数定义内写 `"NoEcho": true`；这是 `Parameters` 下对应参数定义内的参数级元数据，不写在资源 `Properties` 下，用户未要求时不主动添加。
- 关联建立后流水线如何消费变量组属云效侧行为（如流水线 YAML 内部语法），离线材料未核实，使用前必须查云效官方文档，不得臆造。
- 官方文档：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipelinerelations

#### 完整示例：为流水线关联变量组

以下为满足公开基础需求的完整原生 ROS JSON 模板：仅声明一个 `ALIYUN::DEVOPS::PipelineRelations`，逻辑 ID 为 `Primary`；`OrganizationId` 引用 String 参数 `PrimaryOrganizationId`，`PipelineId` 引用 Number 参数 `PrimaryPipelineId`，`RelObjectIds` 引用 Json 参数 `PrimaryRelObjectIds`（`NoEcho` 为 `true`），`RelObjectType` 引用 String 参数 `PrimaryRelObjectType`；输出 `PrimaryResult` 使用 `{"Ref": "Primary"}`。所有参数由调用方提供，均不设默认值；每个资源的 `Properties` 显式写出，仅使用指定的资源、属性与输出，不写入未要求的可选属性、条件、其他资源或额外输出。适用于目标流水线与变量组均已存在、只需为其建立关联关系、不需要条件控制的场景；本例不创建流水线或变量组，仅覆盖模板生成与离线校验，不证明云端关联结果。本例的逻辑 ID、参数名与输出名仅在本公开示例内逐字使用，不构成其他场景的命名要求；业务模板仍以用户指定名称为准。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryOrganizationId": {
      "Type": "String"
    },
    "PrimaryPipelineId": {
      "Type": "Number"
    },
    "PrimaryRelObjectIds": {
      "Type": "Json",
      "NoEcho": true
    },
    "PrimaryRelObjectType": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::DEVOPS::PipelineRelations",
      "Properties": {
        "OrganizationId": {"Ref": "PrimaryOrganizationId"},
        "PipelineId": {"Ref": "PrimaryPipelineId"},
        "RelObjectIds": {"Ref": "PrimaryRelObjectIds"},
        "RelObjectType": {"Ref": "PrimaryRelObjectType"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Ref": "Primary"}
    }
  }
}
```

- 输入说明：`PrimaryOrganizationId`（`String`）经 `Ref` 写入 `Properties.OrganizationId`；`PrimaryPipelineId`（`Number`）经 `Ref` 写入 `Properties.PipelineId`，最终解析值须为数字；`PrimaryRelObjectIds`（`Json`，按要求在其参数定义内标注 `"NoEcho": true`，位于 `Parameters` 下对应参数定义内，不写在资源 `Properties` 下）经 `Ref` 写入 `Properties.RelObjectIds`，调用方提供的取值须解析为 JSON 数组，且按当前约束数组元素应为变量组 ID；`PrimaryRelObjectType`（`String`）经 `Ref` 写入 `Properties.RelObjectType`，取值须在枚举内且按当前约束应为 `VARIABLE_GROUP`（枚举中的 `OOS_APP_ID` 当前不支持）。本例不把上述取值写死在模板里，全部由调用方按约束提供。
- 输出说明：`PrimaryResult` 按题面要求逐字使用 `{"Ref": "Primary"}`，即对已声明资源本身的 `Ref` 引用，符合「引用、命名与条件规则」中 `Ref` 的合法目标；该资源无已核实的 `Fn::GetAtt` 输出属性，故本例不写 `Fn::GetAtt`，不得改写为未经核实的 `Fn::GetAtt` 表达式。该资源 `Ref` 返回值的具体语义离线未核实，本例仅按题面指定表达式交付，不据此推广其他输出写法。
- 条件控制（本例未启用）：若要求按选择参数选择性建立关联，按「引用、命名与条件规则」中的最小条件控制与输出引用写法，在 `Conditions` 中定义条件，资源条目与输出条目挂同一 `Condition`；用户未要求时不主动添加。

## 典型场景：流水线引用主机组完成主机部署编排

在同一 ROS 模板中创建主机组与流水线，完成“构建后主机部署”的编排：

1. 声明 `ALIYUN::DEVOPS::HostGroup`，填齐 `Name`、`OrganizationId`、`ServiceConnectionId` 三个必填属性。
2. 声明 `ALIYUN::DEVOPS::Pipeline`，`Content` 为 YAML 文本，构建及构建后的主机部署阶段写在该 YAML 中；两资源共用同一企业 ID。
3. 需要把主机组标识注入 `Content` 时，用 `{"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}` 取值，再配合 `Fn::Sub` / `Fn::Join` 拼接进 YAML 文本；这会形成隐式创建依赖。注入位置与部署步骤键名属于云效流水线 YAML 语法，离线材料未核实，必须查云效官方文档，不得臆造。
4. 若 `Content` 完全由外部参数提供、未引用主机组，而编排要求主机组先就绪，用 `DependsOn` 显式声明顺序。
5. `Outputs` 分别导出已核实输出属性 `PipelineId` 与 `HostGroupId` 供后续使用。

最短占位示例（仅示意结构；逻辑 ID、参数名一律以用户指定为准，占位符不得原样交付）：

```json
{
  "Resources": {
    "<主机组逻辑ID>": {
      "Type": "ALIYUN::DEVOPS::HostGroup",
      "Properties": {
        "Name": {"Ref": "<主机组名称参数>"},
        "OrganizationId": {"Ref": "<企业ID参数>"},
        "ServiceConnectionId": {"Ref": "<服务连接ID参数>"}
      }
    },
    "<流水线逻辑ID>": {
      "Type": "ALIYUN::DEVOPS::Pipeline",
      "Properties": {
        "Content": {"Ref": "<流水线YAML参数>"},
        "Name": {"Ref": "<流水线名称参数>"},
        "OrganizationId": {"Ref": "<企业ID参数>"}
      }
    }
  },
  "Outputs": {
    "<流水线输出名>": {"Value": {"Fn::GetAtt": ["<流水线逻辑ID>", "PipelineId"]}},
    "<主机组输出名>": {"Value": {"Fn::GetAtt": ["<主机组逻辑ID>", "HostGroupId"]}}
  }
}
```

- 示例中所有 `Ref` 目标参数必须在 `Parameters` 中声明，参数类型与对应属性类型及调用方要求一致。
- Outputs 的 `Label` 等通用写法遵循 `knowledge://clouds/aliyun/products/ros/ros-template.md`；用户明确指定的输出名与表达式逐项按指定落实（以目标资源与属性合法为前提）。
- 资源带 `Condition` 时，引用其属性的输出应使用同一条件（见下节）。

## 引用、命名与条件规则

两个运算符的合法目标必须分别区分，不得合并为同一组：

- `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt`：只能获取已声明资源的合法属性（本页资源为 `PipelineId`、`HostGroupId`）；第一个元素必须是已声明资源的逻辑 ID，参数和伪参数不能作为被取属性的资源，属性名必须在该资源的可导出属性列表内。
- 本页覆盖 `ALIYUN::DEVOPS::VariableGroup` 后，各资源合法的 `Fn::GetAtt` 属性逐资源对应：`Pipeline` → `PipelineId`、`HostGroup` → `HostGroupId`、`VariableGroup` → `VariableGroupId`，不得跨资源取属性；上一条括号中的列举以此逐资源对应为准。
- `ALIYUN::DEVOPS::PipelineRelations` 的离线摘要未列出可用 `Fn::GetAtt` 输出属性：不得对它使用未经核实的属性名或跨资源取属性；它可以作为 `Ref` 的合法目标（已声明资源），需要导出其标识时按用户指定的表达式书写（如 `{"Ref": "<该资源逻辑ID>"}`），`Ref` 返回值含义未核实前先查官方 schema。上一条的逐资源对应列举仅覆盖已核实输出的三类资源，本条按同一“逐资源对应”原则扩展；`Ref` 与 `Fn::GetAtt` 的合法目标仍按上述分别区分，不得合并。

逻辑 ID 保留（通用强制约束）：

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、引用目标与元数据同样优先于本页示例；未授权改动的部分必须原样保留。本页示例中的占位符 ID 不代表任何场景的命名要求。

条件与选择性创建：

- 在 `Conditions` 中定义条件，例如用 `Fn::Equals` 比较 `{"Ref": "<选择参数>"}` 与期望值；条件名与分支取值由用户需求决定。
- 资源条目与 `Outputs` 条目通过 `Condition` 字段关联条件名；条件不成立时资源不创建。
- 资源带 `Condition` 时，通过 `Fn::GetAtt` 引用该资源属性的输出应使用同一条件，避免条件不成立时输出指向不存在的资源。
- 按条件选择性创建是 ROS 通用能力，不是 DEVOPS 的产品限制；场景选择不得推广为产品的全局限制。
- 最小条件控制与输出引用写法（占位符须替换为用户指定名称，不得原样交付）：在 `Conditions` 中写 `"<条件名>": {"Fn::Equals": [{"Ref": "<选择参数>"}, "<期望值>"]}`，两个操作数的顺序按用户要求保留；在资源条目（与 `Type`、`Properties` 同级）写 `"Condition": "<条件名>"`；在输出条目写 `"<输出名>": {"Condition": "<条件名>", "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "<该资源合法输出属性>"]}}`，输出与资源使用同一条件。
- 用户要求为每个分支取值声明条件时，即使某条件暂无资源或输出引用，也逐项声明并核对函数与操作数顺序，不得省略；条件名与分支取值逐字按用户指定。

最小条件控制与输出引用示例（结构片段，非完整模板；仅示意 `Conditions`、资源条目 `Condition` 与输出条目 `Condition` 三处关联；`<...>` 占位符必须替换为用户指定名称，不得原样交付；仅在用户要求按选择参数选择性创建时启用，不主动添加条件、资源或输出）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<选择参数>"}, "<期望值>"]}
  },
  "Resources": {
    "<变量组逻辑ID>": {
      "Type": "ALIYUN::DEVOPS::VariableGroup",
      "Condition": "<条件名>",
      "Properties": {
        "Name": {"Ref": "<变量组名称参数>"},
        "OrganizationId": {"Ref": "<企业ID参数>"},
        "Variables": {"Ref": "<变量列表Json参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<变量组逻辑ID>", "VariableGroupId"]}
    }
  }
}
```

- 三处关联与条件语义：`Conditions` 中定义条件；资源条目在与 `Type`、`Properties` 同级处写 `"Condition": "<条件名>"`，不写在 `Properties` 下；输出条目挂同一 `Condition`，并用 `Fn::GetAtt` 取该已声明资源的合法输出属性（此例为 `VariableGroupId`）。条件不成立时资源不创建，带同一条件的输出也不求值。
- 输入核对：`<选择参数>`、`<变量组名称参数>`、`<企业ID参数>` 为 `String` 参数，`<变量列表Json参数>` 为 `Json` 参数且最终解析值须为列表（JSON 数组，列表项结构以官方 schema 为准）；片段中所有 `Ref` 目标参数都须在完整模板的 `Parameters` 中声明、由调用方提供。`Fn::Equals` 两个操作数的顺序按用户要求保留。`NoEcho`、`Required`、`AllowedValues` 等参数级字段仅在用户明确要求时写入 `Parameters` 下对应参数定义内，不主动添加；用户指定 `AllowedValues` 时按给定顺序逐字写入，要求取值不回显时在承载 `Variables` 的 `Json` 参数定义内写 `"NoEcho": true`。
- 完整模板与适用范围：完整模板还须包含 `ROSTemplateFormatVersion` 为 `2015-09-01` 与全部参数声明，结构参见上文「完整示例：创建变量组并导出其 ID」与 `knowledge://clouds/aliyun/products/ros/ros-template.md`；本片段为省略写法，不得当作完整模板交付。同一写法替换资源类型、必填属性与合法输出属性后适用于 `Pipeline`（`PipelineId`）与 `HostGroup`（`HostGroupId`）。条件控制是 ROS 通用能力，不是 DEVOPS 产品限制；用户未要求条件时不主动添加（见「模板编写通用约束」第 1 条）。

## 模板编写通用约束

1. 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不主动添加用户未要求的资源、条件或输出；可选能力（如 ECS 标签筛选 `EcsLabelKey`/`EcsLabelValue`、`TagIds`、环境绑定 `EnvId`）可以介绍，但须说明启用条件后再写入。
2. 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
3. `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不放在 `Resources` 的 `Properties` 下，不主动添加；参数元数据通用规范见 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。
4. 参数级字段（如 `Required`）本页未核实，须区分两种情况：用户明确指定的（如要求参数必填、指定元数据字段与值）逐字写入 `Parameters` 下对应参数定义，逐项按指定落实，不得因本页未核实而扣写或改写（与上文逻辑 ID、引用目标保留规则一致）；需要确认语法时先查本地 `knowledge://clouds/aliyun/products/ros/template-parameters.md`，再查官方 ROS 模板参数语法，离线仍无法确认时按题面交付并标注未核实项。用户未要求且本页未核实的字段，未确认前不主动写入，不臆断其有效或无效。
5. 嵌套字段必须写明所属资源与完整属性路径（如 `ALIYUN::DEVOPS::HostGroup` 的 `Properties.TagIds` 是 `Properties` 下的列表，不是独立资源）；区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。
6. 任务必需但本页未确认的字段，先查询目标官方 schema（`GetResourceType` 或官方资源文档）；无法确认时明确说明缺口，不臆造参数、取值、嵌套结构或产品范围。
7. 本页资源类型约束仅适用于上述两类资源，不据此删除或限制模板中其他既有资源。
8. 本页现覆盖 `Pipeline`、`HostGroup`、`VariableGroup` 三类资源；第 7 条按类型逐一适用地扩展到这三类：各类型的字段与约束仅约束该类型自身，不据此删除或限制模板中其他既有资源。`VariableGroup` 同样仅写入用户要求、必填或条件必填的属性（可选的 `Description` 不主动写入）。
9. 第 7、8 条的按类型逐一适用同样扩展到 `PipelineRelations`（本页现覆盖 `Pipeline`、`HostGroup`、`VariableGroup`、`PipelineRelations` 四类资源）：各类型的字段与约束仅约束该类型自身，不据此删除或限制模板中其他既有资源。`PipelineRelations` 同样仅写入用户要求、必填或条件必填的属性（四个必填属性之外不主动补齐）；`RelObjectType` 等取值由调用方按枚举提供，不主动写死或补默认值，其枚举与“当前仅支持”限制以官方 schema 为准。

## 查询顺序与重试

1. 先读本地知识：本页与 `knowledge://clouds/aliyun/products/ros/ros-template.md`（参数元数据另见 `template-parameters.md`）；必要时在 `knowledge://clouds/aliyun` 下按资源类型名检索。
2. 本地未覆盖的字段：用 `aliyun_api` 调 `GetResourceType`（`product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<资源类型>"}`）核实属性与输出；或用 `aliyun_doc_search`（ROS 传 category_id=28850）查官方文档；摘要不够时用 `web_fetch` 获取完整文档。
3. 当前环境没有 `aliyun_api` / `aliyun_doc_search` 工具时（离线环境可能不提供），按本页已核实字段交付，明确标注未核实项、仅完成离线校验；不得臆造字段，也不得宣称已执行云端 `ValidateTemplate` 或部署。
4. 遇到服务暂时不可用、DNS 解析失败、超时等临时性错误：短暂等待后对同一调用重试一次；仍失败则按临时故障如实报告，回退到本页已核实字段继续交付，并标注未核实项。不得把临时失败当作 API 或资源类型不受支持，也不得借机臆造字段。
5. 枚举与“当前仅支持”类约束、列表项结构等版本敏感信息，交付前如有疑问以官方 schema 为准。

## 必要校验（离线）

1. 模板可解析为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 仅声明用户要求的资源类型；每个资源的 `Properties` 包含全部必填字段且类型正确（尤其 `ServiceConnectionId` 为 integer）。
3. `Ref` 目标为已声明参数、已声明资源或支持的伪参数；`Fn::GetAtt` 目标为已声明资源，且属性在该资源可用输出列表内（`PipelineId`、`HostGroupId`）。
4. 可选字段仅在用户要求或条件需要时出现；`EcsType` 仅 `ECS_ALIYUN`、`Type` 仅 `ECS`、`TagIds` 长度 0–10 满足约束。
5. 用户指定的逻辑 ID、参数名、参数元数据、引用表达式与输出逐项一致；`Outputs` 仅导出要求的属性。
6. `Condition` 引用的条件名已在 `Conditions` 中定义；条件资源与其依赖输出的条件保持一致。
7. 官方摘要未覆盖的字段（如 `MachineInfos` 列表项结构、`Content` 的 YAML 语法、`Ref` 返回值）使用前按上述查询顺序核实。
8. 以上校验仅覆盖模板结构与离线正确性，不验证企业 ID、服务连接的有效性、权限、库存、云端部署或运行时健康，不得据此宣称部署成功。
9. 涉及 `ALIYUN::DEVOPS::VariableGroup` 时同样执行上述各项：`Name`、`OrganizationId`、`Variables` 必填且类型正确（`Variables` 经 `Json` 参数传入时最终解析为列表），`Fn::GetAtt` 仅可取其 `VariableGroupId`（第 3 条的输出列举按此逐资源扩展）；用户要求的参数级元数据（如 `NoEcho`）逐项核对位于 `Parameters` 下对应参数定义内。
10. 涉及 `ALIYUN::DEVOPS::PipelineRelations` 时同样执行上述各项：`OrganizationId`、`PipelineId`、`RelObjectIds`、`RelObjectType` 四个必填属性齐备且类型正确（依次为 string、number、list、string；`PipelineId` 经 `Number` 参数传入时最终解析为数字；`RelObjectIds` 经 `Json` 参数传入时最终解析为 JSON 数组，按当前约束列表项只能是变量组 ID）；`RelObjectType` 取值在枚举（`VARIABLE_GROUP`/`OOS_APP_ID`）内且当前仅支持 `VARIABLE_GROUP`；该资源无已核实的 `Fn::GetAtt` 可导出属性，未核实前不使用、不得臆造，第 3 条的输出列举不扩展到本资源；用户指定的输出名与表达式逐项核对一致（如 `Ref` 已声明资源），用户要求的参数级元数据（如 `NoEcho`）逐项核对位于 `Parameters` 下对应参数定义内。

## 官方来源

- `ALIYUN::DEVOPS::Pipeline`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipeline
- `ALIYUN::DEVOPS::HostGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-hostgroup
- `ALIYUN::DEVOPS::VariableGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-variablegroup
- `ALIYUN::DEVOPS::PipelineRelations`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-devops-pipelinerelations

本页字段与输出属性依据上述官方文档的离线 GetResourceType 摘要核实；来源 URL 仅记录出处，不需要联网抓取。未覆盖字段与版本差异以实时官方文档和 ROS `GetResourceType` 结果为准。
