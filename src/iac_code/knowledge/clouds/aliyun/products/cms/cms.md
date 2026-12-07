# 云监控（CloudMonitor）CMS ROS 参考

适用范围：阿里云云监控（CloudMonitor，产品代号 CMS）原生 ROS 模板（JSON/YAML）中指标命名空间（Namespace，指标仓库）的创建与查询，覆盖资源 `ALIYUN::CMS::Namespace` 与数据源 `DATASOURCE::CMS::Namespace` 的用途、属性约束、输出属性与引用依赖。本页地址：`knowledge://clouds/aliyun/products/cms/cms.md`；通用模板结构、条件部署、复杂函数与 Outputs 约定见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。字段与约束依据文末官方来源及离线 ROS `GetResourceType` 属性摘要核对，摘要截断处已在正文标注。本页仅支撑模板生成与离线静态校验，不宣称已验证云端部署、库存、权限或运行时健康。

## 导航与查询顺序

1. 两类资源的已核实字段（必填项、AllowedPattern、AllowedValues、输出属性）直接采用本页。
2. 通用模板写法、Outputs 的 Label 约定、Fn::Sub / Fn::Select 等函数用法：查 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
3. 本页未覆盖的字段、取值语义或疑似版本差异：用 `aliyun_api_doc(product="ros", action="GetResourceType", detail="full")` 查询目标资源 schema，或 `aliyun_doc_search` 检索官方文档（ROS 传 `category_id=28850`）；无法确认时在交付中说明，不臆造取值。
4. 临时故障重试：GetResourceType 返回“temporarily unavailable”或文档搜索出现名称解析失败属于临时故障，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，改用本页已核实字段继续，不得据此判定 API 不受支持。
5. 运行环境可能没有 `aliyun_api` 工具（云端 `ValidateTemplate` 不可执行）：改用离线静态校验（见「离线校验清单」），不宣称已完成云端校验。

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

## 离线校验清单

- 模板可解析为合法 JSON/YAML；`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 资源类型拼写正确：`ALIYUN::CMS::Namespace`、`DATASOURCE::CMS::Namespace`；必填属性 `Namespace` 存在。
- `ALIYUN::CMS::Namespace` 的 `Namespace` 属性字面量取值（含传入该属性的参数默认值）匹配 `^[-a-z0-9]+$`；该模式约束仅适用于创建资源，数据源的 `Namespace` 在离线摘要中未列出 `AllowedPattern`，不得对 `DATASOURCE::CMS::Namespace` 的查询名称套用此项检查。已给出的 `Specification` / `RefreshOptions` 取值在各自 AllowedValues 内。
- 所有 `Ref` / `Fn::GetAtt` 目标均已声明且合法，`Fn::GetAtt` 属性名在对应资源输出属性列表内。
- 数据源对同栈创建资源的依赖已通过内在引用或 `DependsOn` 表达，引用依赖一致。
- 使用条件时，`Condition` 引用的条件名已在 `Conditions` 中定义，条件表达式引用的参数已声明。
- 输出可导出且引用目标存在，均定义 `Label`；用户指定的命名、引用表达式与要求保留的内容逐项核对。
- 以上均为离线静态检查，不构成对云端执行结果的验证；云端 `ValidateTemplate` 不可用时，只声明完成离线校验。

## 官方来源

- `ALIYUN::CMS::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-namespace
- `DATASOURCE::CMS::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cms-namespace
- 字段约束另经离线 ROS 资源目录与 GetResourceType 属性摘要核对；摘要截断处已在正文标注，需查询上述官方文档或 `GetResourceType` 确认。
- 通用模板约定：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
