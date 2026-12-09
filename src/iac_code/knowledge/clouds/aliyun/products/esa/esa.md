# 边缘安全加速 ESA（Edge Security Acceleration）ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/esa/esa.md`。

## 适用范围与导航

- 本页覆盖阿里云边缘安全加速 ESA 的两类 ROS 资源：边缘键值 `ALIYUN::ESA::Kv` 与自定义响应页面 `ALIYUN::ESA::Page`，写明用途、必填属性、取值约束、依赖关系与输出属性，依据随任务离线提供的官方 ROS 资源文档及 `GetResourceType` 属性摘要整理（来源见文末）。
- ROS 模板通用结构、常用函数、条件部署与 Outputs 最佳实践见 `knowledge://clouds/aliyun/products/ros/ros-template.md`。
- 本页导航：资源概览、资源关系与依赖、`ALIYUN::ESA::Kv`、`ALIYUN::ESA::Page`、单模板组合示例、模板生成通用规则、必要校验与查询时机、官方来源。
- 覆盖与导航补充：本页另覆盖自定义列表 `ALIYUN::ESA::CustomList`（与上述两类合计三类资源，现行覆盖范围以本条与“资源概览”为准）；其章节位于 `ALIYUN::ESA::Page` 之后、“单模板组合示例（Kv 与 Page）”之前，内含字段约束、依赖与适用条件、输出属性及“CustomList 最小模板示例”。既有 Kv、Page 说明与示例保持原样，新增内容同样依据随任务离线提供的官方 ROS 资源文档及 `GetResourceType` 属性摘要整理（来源见文末）。
- 本页仅支撑模板生成与离线校验，不表示云端库存、命名空间存在性、账号权限、可部署性或运行时健康已验证。其他 ESA 资源类型、未覆盖或标注“待核实”的字段，使用前按“必要校验与查询时机”核对官方 schema；无法确认时向用户明确说明，不写入未经核实的参数值、产品范围或云端部署结论。
- 来源 URL 仅记录出处，无需联网访问；字段与约束以官方 ROS schema 为最终依据。

## 资源概览

| 资源类型 | 用途 | 必填属性 |
| --- | --- | --- |
| `ALIYUN::ESA::Kv` | 在指定命名空间下写入一条边缘 KV 键值记录 | `Namespace`、`Key`、`Value` |
| `ALIYUN::ESA::Page` | 创建自定义响应页面 | `ContentType`、`PageName` |
| `ALIYUN::ESA::CustomList` | 创建自定义列表，列表类别由 `Kind` 指定（`host`、`ip` 或 `asn`） | `Items`、`Kind`、`ListName` |

## 资源关系与依赖

- `ALIYUN::ESA::Kv` 依赖已存在的命名空间：`Namespace` 填命名空间名称，须与创建该命名空间时指定的名称一致。命名空间须先行创建，属于模板外部的前置依赖；名称可由参数传入。命名空间创建接口在离线摘要中拼作 `CreatevNamespace`（疑似笔误，准确接口名以官方文档为准，链接见文末）。摘要未列出命名空间的 ROS 资源类型，不得凭 API 名推断资源类型；如需在模板内创建命名空间并用 `Ref` 引用其名称输出，先查询官方 ROS 资源目录确认资源类型与可用输出属性，未确认前不得虚构此类资源或引用。
- `ALIYUN::ESA::Page` 可独立创建，无已核实的外部前置资源。
- `ALIYUN::ESA::CustomList` 按离线摘要可独立创建，无已核实的外部前置资源：可写属性仅 `Items`、`Kind`、`ListName` 与可选 `Description`，摘要未列出站点、命名空间等前置依赖属性，不得虚构 `SiteId` 等未列出属性；与 `ALIYUN::ESA::Kv`、`ALIYUN::ESA::Page` 之间也无已核实的属性级依赖或固有创建顺序，不要虚构跨资源 `Ref` 依赖。该列表被其他资源或规则引用的方式摘要未覆盖，使用前核对官方文档。
- `ALIYUN::ESA::Kv` 与 `ALIYUN::ESA::Page` 相互独立，官方摘要未给出两者之间的属性级依赖或固有创建顺序，可在同一模板中独立创建，不要虚构跨资源 `Ref` 依赖。取值依赖用 `Ref` / `Fn::GetAtt` 表达；`DependsOn` 仅用于存在真实创建顺序、且隐式依赖（属性 `Ref`）无法表达的场景，指向已声明资源的逻辑 ID（通用 ROS 语义，见 `ros-template.md`），无顺序要求时不必添加。

## ALIYUN::ESA::Kv（边缘键值）

用途：在指定 ESA 命名空间中写入一个键值对。以下属性均直接位于资源的 `Properties` 下（扁平字段，无嵌套配置对象或列表项）。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Key` | string | 是 | 键名，最长 512 字符，不能包含空格或反斜杠（`\`） |
| `Namespace` | string | 是 | 已存在的命名空间名称，须预先创建（见“资源关系与依赖”） |
| `Value` | string | 是 | 键内容；超过 256 字符时系统仅显示首尾各 100 字符，属显示截断行为，不是模板侧内容长度限制；容量上限描述见下方错位警示 |
| `Expiration` | integer | 否 | 过期相关可选字段；摘要描述错位，语义与取值约束使用前须核对官方 schema（见下方警示） |
| `ExpirationTtl` | integer | 否 | 过期相关可选字段；同上，不得凭字段名推断绝对时间戳或相对 TTL 语义 |

可用输出属性（经 `Fn::GetAtt` 获取）：`Value`。`Outputs` 中也可用 `Ref` 引用该资源，`Ref` 返回值的具体语义以官方文档为准。

摘要描述错位警示（待核实）：离线摘要把“键内容最大 2 MB（2 × 1000 × 1000），超过须调用 `PutKvWithHighCapacity`”的描述列在 `Expiration` 条目下，但该文字描述的是键内容（与 `Value` 相关）；把“过期时间不能早于当前时间、以秒级时间戳表示”及一段被截断、语义不完整的条件说明列在 `ExpirationTtl` 条目下，与字段名通常暗示的相对 TTL 语义存在出入。在官方 schema 确认归属前，不得把这些描述当作 `Expiration` / `ExpirationTtl` 的取值规则；2 MB 容量描述虽文字上属于键内容，引用为 `Value` 的硬性上限前也须核对官方文档。任务需要启用过期字段或依赖内容大小上限时，先通过 ROS `GetResourceType` 查询 `ALIYUN::ESA::Kv` 官方 schema 或核对官方资源文档页，确认字段归属与语义；无法确认则不写入模板并在交付说明中注明，不得按错位描述直接写值。

## ALIYUN::ESA::Page（自定义响应页面）

用途：创建 ESA 自定义响应页面。以下属性均直接位于资源的 `Properties` 下（扁平字段，无嵌套配置对象或列表项）。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `ContentType` | string | 是 | HTTP 头中的 Content-Type 字段；AllowedValues：`text/html`、`application/json`，不得写入其他取值 |
| `PageName` | string | 是 | 自定义响应页面的名称 |
| `Content` | string | 否 | 页面内容，须为 Base64 编码字符串，不能直接写原始 HTML；官方示例 `PGh0bWw+aGVsbG8gcGFnZTwvaHRtbD4=` 解码为 `<html>hello page</html>` |
| `Description` | string | 否 | 页面描述 |

可用输出属性（经 `Fn::GetAtt` 获取）：`Content`、`ContentType`、`Description`、`Kind`、`PageId`、`PageName`、`UpdateTime`。`PageId` 为页面标识，常用于 `Outputs`。易错点：`Kind`、`PageId`、`UpdateTime` 只出现在输出属性列表，未列为可写属性，不得写入 `Properties`；如业务需要将其作为输入，先核对官方 schema。

## ALIYUN::ESA::CustomList（自定义列表）

用途：创建 ESA 自定义列表（custom list），列表类别由 `Kind` 限定。以下属性均直接位于资源的 `Properties` 下：`Items` 为列表字段，其余为扁平字符串字段，无其他嵌套配置对象。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Items` | list | 是 | 自定义列表条目，字符串数组。ROS schema 允许 0–500 项，条目的内容应与所选 `Kind` 匹配 |
| `Kind` | string | 是 | 列表类别；AllowedValues：`host`、`ip`、`asn`，不得写入其他取值 |
| `ListName` | string | 是 | 自定义列表的名称 |
| `Description` | string | 否 | 列表描述；仅在用户要求时写入，不主动补齐 |

可用输出属性（经 `Fn::GetAtt` 获取）：`Description`、`Items`、`Kind`、`ListId`、`ListName`、`UpdateTime`。`ListId` 为列表标识，常用于 `Outputs`（如 `{"Fn::GetAtt": ["<资源逻辑 ID>", "ListId"]}`）；输出属性的实际取值取决于云端创建结果，离线校验只核对表达式合法性。`Outputs` 中也可用 `Ref` 引用该资源，`Ref` 返回值的具体语义以官方文档为准。易错点：`ListId`、`UpdateTime` 只出现在输出属性列表，未列为可写属性，不得写入 `Properties`；`Description`、`Items`、`Kind`、`ListName` 既是可写属性也是输出属性，输入约束按上表、输出语义按官方文档分别理解。

环境条件与模板层校验：离线摘要仅覆盖上述属性，并提示其他部署模式的条件必填项须按对应资源定义核对；任务涉及未覆盖属性或条件必填项时，先按“必要校验与查询时机”查询官方 schema，无法确认则如实说明。全部取值可由调用方经参数提供：本例用 `Json` 类型参数传入 `Items` 字符串数组，`Kind`、`ListName` 用 `String` 参数，模板不设 `Default`；任务要求隐藏敏感输入时对相应参数设 `NoEcho: true`，这是任务层的模板做法，不是产品强制约束。按环境/模式条件创建属任务级要求，按“模板生成通用规则”的条件部署条声明 `Conditions` 并在资源与输出上携带 `Condition`，不是本资源的产品级前置条件。模板层可校验的是结构：参数类型、`Ref` 目标、必填属性齐全、字面量取值约束与 `Fn::GetAtt` 输出表达式合法性（逐项清单见“必要校验与查询时机”）；列表的实际创建结果与云端取值不在本页验证范围。

### CustomList 最小模板示例

下面为仅声明 `ALIYUN::ESA::CustomList` 的完整 ROS JSON 最小模板：资源逻辑 ID 为 `Primary`；`Items`、`Kind`、`ListName` 分别用 `Ref` 引用参数 `PrimaryItems`（`Json`，`NoEcho: true`，创建或查看资源栈时遮罩该参数值）、`PrimaryKind`（`String`）、`PrimaryListName`（`String`）；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "ListId"]}`。所有参数由调用方提供，不设 `Default`，仅使用上述资源、属性与输出。本例的逻辑 ID、参数名、输出名与 `NoEcho` 取值是该示例的指定要求，仅在本例中逐字使用，不是产品命名建议；生成业务模板时用户明确指定的命名必须逐字保留（见“模板生成通用规则”）。

输入说明与适用条件：`PrimaryItems` 的实参须为 JSON 字符串数组（0–500 项，条目内容应与 `Kind` 匹配）；`PrimaryKind` 的实参须在 `host`、`ip`、`asn` 内——枚举是产品级资源属性约束，示例参数保持 `String` 类型、未加 `AllowedValues`，取值由调用方提供并按上方字段表核对；`PrimaryListName` 为列表名称字符串。本例不含条件，也不含其他资源、属性或输出；示例仅证明模板生成与离线校验，不代表云端部署或运行时结果已验证。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryItems": { "Type": "Json", "NoEcho": true },
    "PrimaryKind": { "Type": "String" },
    "PrimaryListName": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::ESA::CustomList",
      "Properties": {
        "Items": { "Ref": "PrimaryItems" },
        "Kind": { "Ref": "PrimaryKind" },
        "ListName": { "Ref": "PrimaryListName" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": { "Value": { "Fn::GetAtt": ["Primary", "ListId"] } }
  }
}
```

## 单模板组合示例（Kv 与 Page）

单个 ROS 模板同时创建两类资源的最短结构示例：仅写入必填属性；属性通过 `Ref` 引用已声明参数；`Outputs` 用 `Ref` 引用 Kv 资源（返回值语义以官方文档为准）、用 `Fn::GetAtt` 输出页面 `PageId`。示例中的 `DependsOn` 仅演示顺序表达语法——Kv 与 Page 无固有顺序依赖，实际模板仅在业务明确要求创建顺序且隐式依赖无法表达时才保留。所有逻辑 ID 与参数名均为通用占位符，不是命名建议；用户明确指定的逻辑 ID 必须逐字保留（见通用规则）。示例为语法合法的 JSON，属性与依赖可逐条对照上方字段表及官方来源核验；通用模板最佳实践（如 Outputs 的 Label）以 `ros-template.md` 为准。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "KvNamespace": { "Type": "String" },
    "KvKey": { "Type": "String" },
    "KvValue": { "Type": "String" },
    "PageContentType": { "Type": "String", "AllowedValues": ["text/html", "application/json"] },
    "PageName": { "Type": "String" }
  },
  "Resources": {
    "ExampleKv": {
      "Type": "ALIYUN::ESA::Kv",
      "Properties": {
        "Namespace": { "Ref": "KvNamespace" },
        "Key": { "Ref": "KvKey" },
        "Value": { "Ref": "KvValue" }
      }
    },
    "ExamplePage": {
      "Type": "ALIYUN::ESA::Page",
      "DependsOn": "ExampleKv",
      "Properties": {
        "ContentType": { "Ref": "PageContentType" },
        "PageName": { "Ref": "PageName" }
      }
    }
  },
  "Outputs": {
    "ExampleKvRef": { "Value": { "Ref": "ExampleKv" } },
    "ExamplePageId": { "Value": { "Fn::GetAtt": ["ExamplePage", "PageId"] } }
  }
}
```

## 模板生成通用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户明确指定的参数名等命名同样逐字保留，用户指定的命名及未授权改动的部分必须保留。本页示例中的逻辑 ID 与参数名仅为占位符，不代表任何用户命名要求。
- 引用规则（两个运算符合法目标不同，不得合并为同一组）：
  - `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
  - `Fn::GetAtt` 只能获取已声明资源的合法输出属性（见各资源“可用输出属性”），不能把参数或伪参数作为被取属性的资源。
- 属性取舍：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力（如 `Content`、`Description`、`Expiration`、`ExpirationTtl`）可以介绍，但只在用户要求或启用条件满足且已核实时写入，启用条件以官方 schema 为准。
- 显式落实用户指定值：用户明确指定的模式、版本、规格等须落实到对应 ROS 属性，即使等于服务默认值也显式写入；参数 `AllowedValues` 的顺序按用户要求保留。
- 条件部署：条件定义在 `Conditions`（如 `Fn::Equals` 比较参数 `Ref` 与指定值）；资源与输出定义按需携带 `Condition`。用户明确指定条件名、命名规则或要求每个模式/环境取值各对应一个条件时，按指定名称逐一声明全部条件，包括未被任何资源或输出引用的条件；`Fn::Equals` 的操作数顺序与比较值逐字落实，条件名不得改名、合并或省略。场景性的模式选择、条件开关、参数枚举不得外推为产品全局限制；产品级约束（如 `ContentType` 的 AllowedValues）以官方 schema 为准。
- 资源范围：产品资源类型约束只适用于本次涉及的资源，不据此删除模板中既有的非目标资源。
- 层级核对：嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。参数元数据 `AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写；用户要求参数由调用方提供时不添加 `Default`。
- 列表属性与参数类型：本页示例用 `Json` 参数传入 `ALIYUN::ESA::CustomList` 的 `Items` 字符串数组，并以 `Ref` 引用；`NoEcho` 仅按用户明确要求对指定参数设置，不是产品强制约束，也不得自行给其他参数添加。
- 未确认字段：任务必需但未确认的字段应查询目标官方 schema；无法确认时在交付中说明，不写入未经核实的参数值、产品范围或云端部署结论。

## 必要校验与查询时机

- 交付前离线校验：模板写入后用 `python3 -m json.tool` 或 `json.load` 回读确认 JSON 合法，并逐项核对：`ROSTemplateFormatVersion` 为 `2015-09-01`；顶层键、资源 `Type` 逐字正确；参数类型与 `AllowedValues` 顺序；`Conditions` 表达式（用户指定的条件名逐一声明，含未被资源或输出引用的条件；`Fn::Equals` 操作数顺序与比较值逐项核对）；各资源 `Type` / `Condition` / `Properties`；必填属性齐全（Kv 的 `Namespace`/`Key`/`Value`，Page 的 `ContentType`/`PageName`）；`ContentType` 取值在 AllowedValues 内；字面量 `Key` 不超过 512 字符、无空格、无反斜杠；提供的 `Content` 为合法 Base64；每个 `Ref` 目标均为已声明资源、已声明参数或支持的伪参数；每个 `Fn::GetAtt` 的资源已声明且属性在该资源的可用输出属性列表内；`Outputs` 按要求输出；用户指定的逻辑 ID、参数名与引用表达式逐项保留，未被改名或替换。属性名、必填性、枚举与输出属性逐条对照本页与官方文档核验。
- CustomList 补充核对：声明 `ALIYUN::ESA::CustomList` 时，必填属性 `Items`/`Kind`/`ListName` 齐全；字面量 `Kind` 在 `host`/`ip`/`asn` 内；`Items` 为字面量数组时包含 0–500 项字符串，经参数传入时核对该参数 `Type` 为 `Json`（实参为 0–500 项的 JSON 字符串数组）；`Fn::GetAtt` 仅取 `Description`/`Items`/`Kind`/`ListId`/`ListName`/`UpdateTime` 等已列输出属性；用户指定的 `NoEcho` 等参数元数据逐项保留核对。以上仅校验模板语法与结构，不表示已验证云端创建结果。
- 查询顺序：先读本页获取已核实字段与约束；通用模板结构读 `knowledge://clouds/aliyun/products/ros/ros-template.md`；未覆盖或待核实字段按 iac-aliyun 技能约定用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 查询资源 schema；文档检索用 `aliyun_doc_search(keywords="<资源类型或主题>", category_id=28850)`；仍无法确认则在交付说明中注明。环境未提供 `aliyun_api` 但暴露 `aliyun_api_doc` 等文档查询工具时，用其核对官方文档；均不可用时改用本页与所记官方来源等离线知识，仅做离线校验并如实说明，不得宣称已执行云端查询或校验。
- 瞬时故障重试：工具返回瞬时错误（如工具暂时不可用），或文档检索遇网络故障（如名称解析失败）时，短暂等待后对同一调用原样重试一次；仍失败则如实报告，不反复重试同一失败调用，不得据此认定 API 或资源不受支持，也不编造字段值；改用本页与所记官方来源 URL 等离线知识，并在交付说明中标注未核实字段与核实局限。
- 云端校验（条件适用）：环境提供 `aliyun_api` 工具时，可按 iac-aliyun 技能调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 校验模板，`TemplateURL` 支持当前工作目录内的本地文件路径，避免把大模板内容直接作为参数传递；工具不可用时仅做上述离线校验，并在交付中说明未执行云端校验。
- 离线校验仅证明语法与结构；命名空间是否存在、配额、权限与部署结果不在本页验证范围内。

## 官方来源

- `ALIYUN::ESA::Kv`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-kv
- `ALIYUN::ESA::Page`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page
- `ALIYUN::ESA::CustomList`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-customlist
- 命名空间创建接口（摘要拼作 `CreatevNamespace`，名称以该文档为准）：https://help.aliyun.com/document_detail/2850317.html

以上字段与约束取自随任务离线提供的官方产品知识摘要（ROS 资源目录与 `GetResourceType` 属性摘要）；来源 URL 仅记录出处，无需联网访问。