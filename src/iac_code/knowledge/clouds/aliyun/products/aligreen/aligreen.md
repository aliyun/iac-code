# 内容安全 Aligreen ROS 产品参考

本页 Wiki 路径：`knowledge://clouds/aliyun/products/aligreen/aligreen.md`。适用于编写与离线校验涉及内容安全 Aligreen 的阿里云 ROS 原生模板（JSON），覆盖 `ALIYUN::Aligreen::BizType` 与 `ALIYUN::Aligreen::Callback` 的用途、属性约束、可用输出与引用写法。字段与约束依据 ROS 官方资源文档的 GetResourceType 属性摘要核实（来源见文末），摘要截断处已标注查询时机，不臆造取值。本页仅支撑模板生成与离线校验，不表示已验证云端库存、权限、部署或运行时健康。

## 导航

- [资源概览与关系](#资源概览与关系)
- [ALIYUN::Aligreen::BizType](#aliyunaligreenbiztype)
- [ALIYUN::Aligreen::Callback](#aliyunaligreencallback)
- [典型场景：同一模板创建业务场景与审核回调](#典型场景同一模板创建业务场景与审核回调)
- [引用与命名通用规则](#引用与命名通用规则)
- [易错差异](#易错差异)
- [模板编写与必要校验](#模板编写与必要校验)
- [查询顺序与临时故障处理](#查询顺序与临时故障处理)
- [官方来源](#官方来源)

## 资源概览与关系

| 资源类型 | 用途 | 必填属性 | Fn::GetAtt 可用输出 |
| --- | --- | --- | --- |
| `ALIYUN::Aligreen::BizType` | 创建内容审核的业务场景（BizType），可选择是否导入行业模板配置 | `BizTypeName`、`CiteTemplate` | `BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo` |
| `ALIYUN::Aligreen::Callback` | 配置审核结果回调，将指定审核结论的机器审核或自助审核结果通知到 `CallbackUrl` | `CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl` | `CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType` |

属性层级：两资源的属性均直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象；`CallbackSuggestions`、`CallbackTypes` 为 list 类型，其列表项是枚举字符串（JSON 数组元素），不是嵌套对象。不得凭字段名或 API/SDK 参数推断 ROS 层级。

依赖关系核实结论：按官方属性摘要，`Callback` 的 `Properties` 不含指向 `BizType` 的引用字段，`BizType` 也不含指向 `Callback` 的字段；两资源属性层面相互独立，可在同一模板中并列声明，无属性级强制依赖，不需要虚构关联字段。若业务上需关联，或需确认摘要未覆盖的关联字段与版本差异，应先查询 ROS `GetResourceType` 官方 schema，不臆造属性或依赖。如确有创建顺序要求，可用 ROS 通用的 `DependsOn` 显式声明（仅在用户要求时添加，不默认追加）；资源与输出均可绑定 `Condition` 实现条件创建，`Fn::Equals` 等条件函数属 ROS 通用能力，按用户要求编写，非本产品专属约束，也不把某场景的条件开关推广为产品限制。

## ALIYUN::Aligreen::BizType

用途：创建客户自定义的内容审核业务场景，供审核策略与回调配置按场景区分。

必填属性（完整路径相对该资源的 `Properties`）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.BizTypeName` | string | 业务场景名称；不超过 32 个字符，仅限英文字母、数字、下划线 |
| `Properties.CiteTemplate` | boolean | 是否导入行业模板配置；默认 `false`，`true` 表示导入行业模板配置。完整取值语义在离线摘要中被截断，需要精确语义时查询官方文档 |

可选属性（仅在用户要求或任务条件需要时启用，不主动补默认值）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.BizTypeImport` | string | 创建时作为导入来源的已有业务场景名称。其与 `CiteTemplate`、`IndustryInfo` 的联动约束摘要未完整给出，使用前查询官方 schema |
| `Properties.Description` | string | 业务场景描述；允许中文、英文、数字、下划线组合；长度上限在摘要中截断，需要时查询官方 schema |
| `Properties.IndustryInfo` | string | 行业分类；具体取值见 CreateBizType API 文档（链接见[官方来源](#官方来源)） |

`Fn::GetAtt` 可用输出：`BizTypeName`、`CiteTemplate`、`Description`、`IndustryInfo`。易错点：`BizTypeImport` 是输入属性但不在输出列表中，不能对其使用 `Fn::GetAtt`。

## ALIYUN::Aligreen::Callback

用途：配置审核结果的消息通知，将检测结果回调到业务服务的 URL。

必填属性（完整路径相对该资源的 `Properties`）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.CallbackName` | string | 回调名称；不超过 20 个字符，允许中文、英文、数字、下划线（`_`） |
| `Properties.CallbackSuggestions` | list | 支持消息通知的审核结果列表；列表项为枚举字符串：`block`（确认违规）、`review`（疑似违规）、`pass`（正常）；列表长度 Min 1、Max 3 |
| `Properties.CallbackTypes` | list | 回调类型列表；列表项为枚举字符串：`machineScan`（机器审核结果通知）、`selfAudit`（自助审核通知）；列表长度 Min 1、Max 2 |
| `Properties.CallbackUrl` | string | 检测结果回调的目标 URL |

可选属性（仅在用户要求或任务条件需要时启用）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.CryptType` | integer | 加密算法，用于校验回调请求确实由阿里云内容安全服务发往业务服务；`AllowedValues: [0, 1]`；各取值含义在摘要中截断，使用前查询官方 schema |

`Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。易错点：`CallbackId` 仅为创建后的输出属性，不是 `Properties` 可写属性，不能写入输入，常用于 Outputs。

参数承载：string 属性可经 `Ref` 引用 `String` 类型参数；list 属性既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入。列表经参数传入时参数 `Type` 应为 `Json`，不要用 `String` 参数直接承载列表。

## 典型场景：同一模板创建业务场景与审核回调

在同一 ROS 模板中并列声明一个 `BizType` 与一个 `Callback`：业务场景名称与是否引用行业模板通过参数传入，回调按必填属性配置。以下为占位符最短局部示例，不是完整模板答案（完整模板还需 `ROSTemplateFormatVersion: "2015-09-01"`）；尖括号占位符须替换为实际名称，用户指定的逻辑 ID、参数名与输出名必须逐字使用；枚举取值仅为示意，实际取值按任务要求与上文约束确定。

```json
{
  "Parameters": {
    "<BizTypeNameParam>": { "Type": "String" },
    "<CiteTemplateParam>": { "Type": "Boolean" },
    "<CallbackNameParam>": { "Type": "String" },
    "<CallbackSuggestionsParam>": { "Type": "Json" },
    "<CallbackUrlParam>": { "Type": "String" }
  },
  "Resources": {
    "<BizTypeLogicalId>": {
      "Type": "ALIYUN::Aligreen::BizType",
      "Properties": {
        "BizTypeName": { "Ref": "<BizTypeNameParam>" },
        "CiteTemplate": { "Ref": "<CiteTemplateParam>" }
      }
    },
    "<CallbackLogicalId>": {
      "Type": "ALIYUN::Aligreen::Callback",
      "Properties": {
        "CallbackName": { "Ref": "<CallbackNameParam>" },
        "CallbackSuggestions": { "Ref": "<CallbackSuggestionsParam>" },
        "CallbackTypes": ["machineScan"],
        "CallbackUrl": { "Ref": "<CallbackUrlParam>" }
      }
    }
  },
  "Outputs": {
    "<BizTypeNameOutput>": {
      "Value": { "Fn::GetAtt": ["<BizTypeLogicalId>", "BizTypeName"] }
    },
    "<CallbackIdOutput>": {
      "Value": { "Fn::GetAtt": ["<CallbackLogicalId>", "CallbackId"] }
    }
  }
}
```

要点：

- `BizTypeName` 对应 String 参数、`CiteTemplate` 对应 Boolean 参数，参数 `Type` 必须与属性类型一致；`CiteTemplate` 为必填，即使取默认值 `false` 也须显式声明。
- `CallbackSuggestions`、`CallbackTypes` 是列表，单个取值也必须写成列表，且满足各自枚举与长度约束；列表可直接写 JSON 数组（如示例中的 `CallbackTypes`），也可经 `Ref` 引用 `Json` 参数（如示例中的 `CallbackSuggestions`）。
- 示例仅填写必填属性；`Description`、`IndustryInfo`、`BizTypeImport`、`CryptType` 等可选属性只在用户要求或条件必填时加入。
- 输出属性用 `Fn::GetAtt` 从已声明资源获取，如 `BizTypeName`、`CallbackId`。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID 应逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。不固化具体场景的 ID 不代表可以忽略当前用户的命名要求；用户指定的命名及未授权改动的部分必须保留。本页占位符仅用于说明结构，不能覆盖用户命名。
- `Ref` 与 `Fn::GetAtt` 的合法目标集合不同，不得合并为同一组规则：
  - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（以 ROS 官方模板语法为准）。
  - `Fn::GetAtt`：只能获取已声明资源的合法属性；第一个元素必须是 `Resources` 中已声明的资源逻辑 ID，参数或伪参数不能作为被取属性的资源；第二个元素必须在该资源的可用输出列表内。
- 属性补齐范围：生成或修改模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或默认值；必填属性即使等于服务默认值（如 `CiteTemplate` 的 `false`）也必须显式写入。用户明确指定的取值（含等于服务默认值的模式、版本或规格）必须显式写入对应 ROS 属性，回读确认无遗漏。可选能力（如 `CryptType`、`Description`、`IndustryInfo`、`BizTypeImport`）可以介绍，但启用须有用户要求或明确条件。
- 只声明用户要求的资源与输出。参数元数据（如 `NoEcho`、`AllowedValues`、`AssociationProperty`、`AssociationPropertyMetadata`、`Description`）与输出元数据（如 `Label`、`Description`）仅在用户或题面明确指定字段和值时填写，不主动添加：参数元数据位于 `Parameters` 下对应参数的定义内，输出元数据位于 `Outputs` 下对应输出的定义内；题面逐个参数指定的元数据须逐参数落实并复核。

## 易错差异

- `BizTypeName` 与 `CallbackName` 字符集和长度不同：前者不超过 32 字符、不含中文；后者不超过 20 字符、可含中文。不要互相套用。
- `CallbackSuggestions` 与 `CallbackTypes` 枚举与长度上限不同（3 与 2），只能使用各自枚举值；空数组或超长不合法，不得混用取值。
- `CryptType` 为 integer，仅允许 0、1，不是字符串。

## 模板编写与必要校验

- 模板交付复核以题面明确给出的资源逻辑 ID、参数名、属性引用及要求保留的内容为准，逐项核对模板中的引用表达式；即使知识库示例使用另一种有效写法，也按题面约束输出。
- 任务必需但未确认的字段（含本页标注的截断部分与版本差异），应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认的，在交付说明中明确指出，不臆造参数值、产品支持范围或云端部署结果。
- 离线校验至少覆盖：模板为合法 JSON 且 `ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型正确；必填属性齐全；类型、枚举、列表长度、字符数上限与 `AllowedValues` 符合上表；参数类型匹配；`Ref` / `Fn::GetAtt` 目标均已声明且类别合法，`Fn::GetAtt` 的属性在对应资源官方输出列表内；仅包含用户要求的资源与输出，未擅自添加可选默认值或题面未要求的元数据。
- 使用条件创建时另需核对：条件名称与参数 `AllowedValues` 按题面逐字一致；`Fn::Equals` 等条件函数的操作数顺序与取值符合题面（如第一个操作数 `Ref` 引用选择参数、第二个为对应比较值）；题面要求绑定条件的资源与输出均已写入对应 `Condition`，无遗漏。条件名称同样属用户指定命名，不得改名。题面要求声明的条件必须全部声明，不得因未被任何资源或输出引用而省略。
- 校验边界：以上属于模板生成与离线校验，离线校验通过不代表云端部署、库存、权限或运行时健康已验证，交付时不做此类宣称。

## 查询顺序与临时故障处理

1. 优先使用本页与随任务提供的离线官方 schema 摘要完成属性与输出核对。
2. 字段缺失、被截断或涉及版本差异时，用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})`（如传入 `ALIYUN::Aligreen::Callback`）确认必填性、类型、AllowedValues、Length 与输出属性；需要语义或枚举补充说明时用 `aliyun_doc_search`（ROS 传 `category_id=28850`）或查文末官方文档 URL。
3. 瞬时失败重试：ROS/GetResourceType 返回“暂时不可用”时，短暂等待后对同一调用重试一次；仍失败则按临时故障如实报告，并基于已确认的离线知识继续编写，不得把该 API 当作不支持，也不得因此臆造字段。
4. 文档搜索遇到网络/DNS 瞬时错误（如域名解析失败）时同样重试一次；仍失败则改用本页已引用的官方文档 URL，并说明未确认项。
5. 来源 URL 仅记录出处；离线环境下不要尝试联网抓取这些 URL。

## 官方来源

- `ALIYUN::Aligreen::BizType` 官方资源文档：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype>
- `ALIYUN::Aligreen::Callback` 官方资源文档：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback>
- CreateBizType API 文档（`IndustryInfo` 行业分类取值）：<https://help.aliyun.com/document_detail/210982.html>

本页属性约束按上述官方文档的离线摘要核实；摘要中被截断的部分（`CiteTemplate` 完整取值语义、`Description` 长度上限、`CryptType` 各取值含义、`BizTypeImport` 与 `CiteTemplate` 联动）已在正文标注，使用前应通过官方文档或 ROS `GetResourceType` schema 核实。
