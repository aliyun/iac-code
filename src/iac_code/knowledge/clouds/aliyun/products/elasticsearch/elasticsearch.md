# 阿里云 Elasticsearch ROS 资源参考

本页覆盖阿里云 Elasticsearch 的两类 ROS（资源编排服务）资源：`ALIYUN::ElasticSearch::Instance`（集群实例）与 `ALIYUN::ElasticSearchServerless::App`（Serverless 应用）。属性、必填项、类型、枚举、条件约束、依赖关系与 `Fn::GetAtt` 返回值依据官方 ROS 资源文档的离线摘要（`GetResourceType` 属性摘要）按资源分别核对，来源 URL 见文末「官方来源」。摘要截断或未覆盖的内容标注「待核实」，写入模板前按「字段核实与查询顺序」确认。资源类型、属性名、参数名、枚举值、API 名称、文件路径、URL 与代码示例保持原文，不翻译为无效标识。

**适用条件**：仅用于 ROS 模板生成与离线结构校验（`ValidateTemplate`）；本页不宣称库存、权限、部署或运行时健康已验证。单个场景的选择不得推广为产品全局限制；本页资源类型约束仅适用于上述两类资源，不据此删除模板中既有的非目标资源。ROS 模板通用结构、条件部署与函数用法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范（`AssociationProperty`、`Label`、分组）见 [ROS 模板参数](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 导航

- 资源选择：
  - 需要自选版本、数据节点/专有主节点/Kibana 节点规格并部署在 VPC 内的集群 → `ALIYUN::ElasticSearch::Instance`。
  - 需要 Serverless 应用形态（按配额与场景配置）→ `ALIYUN::ElasticSearchServerless::App`；本页只记录经官方文档确认的属性与返回值，其余能力标注待核实。
  - 两类资源的属性集与 `Fn::GetAtt` 返回值集合不同，不得混用（见各资源小节）。
- 章节：[资源关系与选型](#资源关系与选型)、[通用引用与命名规则](#通用引用与命名规则)、[ALIYUN::ElasticSearch::Instance](#aliyunelasticsearchinstance)、[ALIYUN::ElasticSearchServerless::App](#aliyunelasticsearchserverlessapp)、[典型场景示例](#典型场景示例)、[字段核实与查询顺序](#字段核实与查询顺序)、[必要校验与易错点](#必要校验与易错点)、[官方来源](#官方来源)。

## 资源关系与选型

- `ALIYUN::ElasticSearch::Instance`：Elasticsearch 集群实例，部署在专有网络中。`VSwitchId` 必填，指向已存在的交换机（VSwitch，隶属 VPC）；交换机 ID 可由调用方参数传入，或 `Ref` 模板中已声明的交换机资源（如 `ALIYUN::ECS::VSwitch`），实例创建依赖该交换机及其所属 VPC 已就绪。可选配套能力：专有主节点（`MasterNode`）、Kibana 节点（`KibanaNode`）、公网访问（`EnablePublic`）与 IP 白名单等。
- `ALIYUN::ElasticSearchServerless::App`：Elasticsearch Serverless 应用，独立资源类型，属性集与 Instance 不通用：版本用 `AppVersion`（不是 `Version`）、认证用 `Authentication`（不是 `Password`）、配额用 `QuotaInfo`；公网/私网访问用 `Network`/`PrivateNetwork` 列表配置。
- 易错差异：不得把 Instance 的 `Password`、`Version`、`VSwitchId`、`DataNode` 等属性写入 App，也不得把 App 的 `AppName`、`Scenario` 等写入 Instance；两者的 `Fn::GetAtt` 返回属性集不同，分别见下文清单。
- 嵌套配置对象属性路径：实例的 `DataNode`、`MasterNode`、`KibanaNode`、`YMLConfig`，应用的 `Authentication`、`QuotaInfo`、`Network`、`PrivateNetwork`、`LogProConfiguration` 的内部子字段未包含在本页依据的官方摘要中，一律标注待核实。配置对象完整路径记为 `Properties.<属性>.<子字段>`，列表项记为 `Properties.<属性>[].<子字段>`；使用前查询 ROS `GetResourceType` 对应资源 schema 或官方文档确认，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 通用引用与命名规则

以下规则适用于所有 ROS 资源，不限于本页两类资源；正文各处须保持一致。

- **逻辑 ID 逐字保留**：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户明确指定的引用目标（含 `Fn::GetAtt` 的属性名）同样逐项照办，本页示例的写法与属性选择不得替代用户指定。「禁止固化测试题 ID」不代表可以忽略当前用户的命名要求；本页只写入通用保留规则，不写入任何场景的具体逻辑 ID，示例中的名称均为占位符。修改已有模板时，只改动用户要求范围内的部分，用户指定的命名及未授权改动的内容必须保留。
- **Ref 的合法目标**：模板中已声明的资源（返回其物理 ID/引用值）、已声明的参数（返回参数值）、支持的 ROS 伪参数（具体清单以 ROS 官方文档及上文 ROS 模板页为准）。
- **Fn::GetAtt 的合法目标**：只能获取已声明资源的合法输出属性，格式 `["逻辑ID", "属性名"]`，属性名须在该资源支持的返回值列表内（见各资源「Fn::GetAtt 返回值」）；不得把参数或伪参数当作被取属性的资源。两个运算符的合法目标集合不同，分别适用，不得合并为同一组规则或混用。
- **属性补充原则**：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（即使官方文档给出默认值）。用户明确指定的取值（含资源模式、版本、规格或配套云服务选择）即使等于服务默认值，也必须显式写入对应 ROS 属性，回读时确认无遗漏。常用可选能力在下文按启用条件介绍，是否写入模板取决于用户要求与条件必填规则。
- **敏感参数与 map 传参**：密码、认证信息等敏感参数按用户要求设 `NoEcho: true`；map 属性可由 `Type: Json` 的参数经 `Ref` 整体传入，结构由调用方提供；string 属性由 `Type: String` 参数经 `Ref` 传入。
- **参数元数据**：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters.<参数名>` 定义内，仅按用户明确指定的字段和值填写，不臆造未要求的元数据（参数规范见上文 ROS 模板参数页）。
- **条件一致性**：资源带 `Condition` 时，引用该资源的输出应设置相同条件，避免条件为假时对未创建资源取属性。条件通常由 `Fn::Equals` 比较 `Ref` 参数值与枚举值构成。
- **未确认字段先核实**：任务必需但本页未确认的字段（尤其 map/list 子字段、新版本枚举），先查询目标官方 schema（见「字段核实与查询顺序」）；无法确认时向用户如实说明，不得臆造默认值或部署能力，也不得凭字段名或 API/SDK 参数推断 ROS 层级。
- **校验约束**：模板应能通过 ROS `ValidateTemplate`（校验结构、引用与属性合法性），这是可验证约束；交付前本地回读并做 JSON 解析与逐项约束核对。校验通过不代表库存、权限、部署或运行时健康已验证。

## ALIYUN::ElasticSearch::Instance

经典阿里云 Elasticsearch 实例，适用于需要自管集群节点、版本与网络配置的场景。

### 必填属性（Properties 下）

| 属性 | 类型 | 约束与说明 |
| --- | --- | --- |
| `DataNode` | map | 数据节点配置。可由 `Type: Json` 参数经 `Ref` 整体传入。内部子字段离线摘要未展开，待核实（见「资源关系与选型」），不得凭字段名或 API/SDK 参数推断 ROS 层级。 |
| `Password` | string | 实例密码，长度 8–32 位，须包含官方规定字符类别中的至少三类；摘要自 “uppercase” 起截断，完整类别清单与允许特殊字符待核实。建议经 `NoEcho: true` 的 String 参数传入。 |
| `VSwitchId` | string | 交换机 ID，实例所在专有网络入口。由调用方参数提供，或 `Ref` 模板中已声明的交换机资源（见「依赖关系」）。 |
| `Version` | string | Elasticsearch 版本。摘要列举 `5.5.3_with_X-Pack`、`6.3_with_X-Pack`、`6.7_with_X-Pack`、`7.4_with_X-Pack`、`6.8`、`7.4`、`7.7` 等，非穷尽；当前可用版本以官方 schema 为准。 |

### 可选属性与条件约束（仅在用户要求或条件必填时写入）

| 属性 | 类型 | 约束/枚举/启用条件 |
| --- | --- | --- |
| `DeleteType` | string | 释放类型，AllowedValues：`immediate`、`protective`。`immediate` 在释放时立即删除集群和数据。`protective`（默认）先冻结实例 24 小时，再清除数据。 |
| `Description` | string | 实例描述，0–128 字符（Length Max 128），可含数字、字母、下划线（_）、连字符（-）；摘要截断处之后的附加约束待核实。 |
| `EnableKibanaPrivate` | boolean | 是否开启 Kibana 内网访问。 |
| `EnableKibanaPublic` | boolean | 是否开启 Kibana 公网访问。 |
| `EnablePublic` | boolean | 是否开启公网访问；为 `true` 时分配公网地址。摘要默认 `false`。 |
| `InstanceCategory` | string | 版本类型，AllowedValues：`x-pack`、`IS`。`x-pack`：商业版或内核增强版（未启用 Indexing Service 与 OpenStore）；`IS` 的说明在摘要中截断，待核实。 |
| `InstanceChargeType` | string | 付费类型，说明中的规范取值 `PrePaid`（预付费）、`PostPaid`（后付费），摘要默认 `PostPaid`；AllowedValues 另含 `PayAsYouGo`、`Subscription`、`Prepaid` 等多种同义写法，完整枚举以官方 schema 为准。 |
| `KibanaNode` | map | 专有 Kibana 节点配置；子字段待核实（查询官方 schema）。 |
| `KibanaWhitelist` | list | Kibana 公网 IP 白名单，配合 Kibana 公网访问使用。 |
| `MasterNode` | map | 专有主节点配置；指定后即创建专有主节点。子字段待核实。 |
| `Period` | integer | 购买时长，仅 `InstanceChargeType` 为 `PrePaid` 时有效；AllowedValues：1–9、12、24、36；摘要以月为单位描述，与 `PeriodUnit` 组合的取值范围以官方 schema 为准。 |
| `PeriodUnit` | string | 预付费时长单位，AllowedValues：`Month`、`Year`；摘要默认 `Month`。 |
| `PrivateWhitelist` | list | VPC 内网 IP 白名单。 |
| `PublicWhitelist` | list | 公网 IP 白名单；需要公网访问时，通过 ROS 属性 `EnablePublic` 启用，再配置 `PublicWhitelist`。 |
| `ResourceGroupId` | string | 资源组 ID。 |
| `Tags` | list | 标签，最多 20 个（Length Max 20）；列表项为含 `Key`、`Value` 的对象，完整路径 `Properties.Tags[].Key`（必填）、`Properties.Tags[].Value`。 |
| `YMLConfig` | map | 集群 YML 配置（对应控制台集群配置页 YML Configuration）；可配置项在摘要中截断，待核实。 |
| `ZoneCount` | integer | AllowedValues：1、2、3；摘要未提供描述，语义待核实。 |
| `ZoneId` | string | 实例可用区 ID。 |

> 默认值说明：`EnablePublic=false`、`InstanceChargeType=PostPaid`、`PeriodUnit=Month` 为离线摘要明确给出的默认值，仅作用户未指定时的行为说明；按「属性补充原则」，不主动把这些可选默认值写入模板。

### 依赖关系

- 网络：`VSwitchId` 必填，实例依赖已存在的交换机（隶属 VPC，通常由已声明的 `ALIYUN::ECS::VSwitch` 资源或既有网络提供）；模板中用 `Ref` 引用已声明的交换机资源或调用方参数。`PrivateWhitelist` 作用于 VPC 内网，`PublicWhitelist` 以公网访问开启为前提。
- 计费：`Period` / `PeriodUnit` 仅在 `InstanceChargeType=PrePaid` 时生效（条件依赖）。
- 节点：`DataNode` 必填；`MasterNode`、`KibanaNode` 指定后创建对应专有节点。
- `ZoneId` / `ZoneCount` 与节点/网络配置的具体耦合以官方 schema 为准。

### Fn::GetAtt 返回值

合法返回值仅限：`Arn`、`Domain`、`InstanceChargeType`、`InstanceId`、`KibanaDomain`、`KibanaPort`、`Port`、`PublicDomain`、`Status`、`VSwitchId`、`Version`。

- `InstanceId`：实例 ID，常用于 `Outputs` 引用（见典型场景示例）。
- `VSwitchId`、`Version`、`InstanceChargeType` 既是输入属性也是合法返回属性，可用 `Fn::GetAtt` 从已声明的实例资源获取。
- `EnablePublic=true` 时分配公网地址（摘要明示），`PublicDomain` 为公网域名返回值；其返回条件细节以官方文档为准。

## ALIYUN::ElasticSearchServerless::App

阿里云 Elasticsearch Serverless 版应用。仅记录经官方文档确认的属性与返回值；无证据的能力标注「待核实」。

### 必填属性（Properties 下）

| 属性 | 类型 | 约束与说明 |
| --- | --- | --- |
| `AppName` | string | Serverless 应用名称。 |
| `Authentication` | map | 认证配置不可为空。用于设置初始用户密码的结构为 `Authentication.BasicAuth[].Password`，每项须填写 `Password`，通过没有默认值的 `NoEcho: true` 参数传入。 |
| `QuotaInfo` | map | 配额配置。子字段未包含在离线摘要中，待核实。 |

### 可选属性

| 属性 | 类型 | 约束/枚举 |
| --- | --- | --- |
| `AppVersion` | string | 当前 ROS `GetResourceType` 返回 `7.10`、`8.17`，默认 `7.10`。公开属性表只列出 `7.10`，使用 `8.17` 前查询目标环境的 schema。 |
| `Description` | string | 应用描述。 |
| `LogProConfiguration` | map | 日志 Pro 配置；启用条件与子字段待核实。 |
| `Network` | list | 公网配置；列表项结构待核实。 |
| `PrivateNetwork` | list | 私网配置；列表项结构待核实。 |
| `Scenario` | string | 应用场景，AllowedValues：`SEARCH`、`LOG_PRO`、`GENERAL`。 |

### Fn::GetAtt 返回值

合法返回值仅限：`InstanceId`、`PrivateESDomain`、`PrivateKibanaDomain`、`PublicESDomain`、`PublicKibanaDomain`、`Username`。

- 与 `ALIYUN::ElasticSearch::Instance` 的易错差异：本资源没有 `Port`、`Domain`、`Status`、`Arn` 等返回值；实例 ID 同样经 `InstanceId` 获取。`Fn::GetAtt` 只使用上述已确认属性，不得凭记忆补充未列出的属性名。
- 公网/私网域名返回值与 `Network`/`PrivateNetwork` 配置的对应条件官方摘要未展开，待核实；不得据此宣称未经确认的访问能力。

### 参数化写法（通用）

`AppName` 为 string，可由 `Type: String` 参数经 `Ref` 传入；`Authentication`、`QuotaInfo` 为 map，可由 `Type: Json` 参数经 `Ref` 传入，认证、配额等敏感参数按用户要求设 `NoEcho: true`。输出实例 ID 用 `{"Fn::GetAtt": ["<AppLogicalId>", "InstanceId"]}`，其中 `<AppLogicalId>` 为用户指定或模板中已声明的资源逻辑 ID，逐字使用。资源带 `Condition` 时，其输出应设置相同条件。

### 待核实（无官方证据，不得臆造）

- `Authentication`、`QuotaInfo`、`Network`、`PrivateNetwork`、`LogProConfiguration` 的嵌套子字段与完整属性路径。
- Serverless 应用与 VPC/VSwitch 的具体依赖属性路径（`Network` / `PrivateNetwork` 暗示网络配置，但子字段未确认）。
- 部署行为、库存、权限、运行时健康等能力：本页不宣称已验证。
- 上述内容编写模板前应查询官方 `GetResourceType` / schema；无法确认时显式标注「待核实」。

## 典型场景示例

场景：在 ROS 模板中声明一个 `ALIYUN::ElasticSearch::Instance` 资源，并通过 `Outputs` 用 `Fn::GetAtt` 引用其 `InstanceId`。下例为最短占位符模板：逻辑 ID、参数名、输出名均为占位符，实际使用时替换为用户指定名称并逐字保留，同步所有 `Ref`/`Fn::GetAtt` 表达式；`DataNode` 的嵌套内容由调用方经 Json 参数提供（子字段按官方 schema 填写）；未含任何可选默认值。该示例按可通过 `ValidateTemplate` 设计（结构、引用与必填属性齐备）。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "EsVersion": { "Type": "String" },
    "EsVSwitchId": { "Type": "String" },
    "EsPassword": { "Type": "String", "NoEcho": true },
    "EsDataNode": { "Type": "Json" }
  },
  "Resources": {
    "EsInstance": {
      "Type": "ALIYUN::ElasticSearch::Instance",
      "Properties": {
        "Version": { "Ref": "EsVersion" },
        "VSwitchId": { "Ref": "EsVSwitchId" },
        "Password": { "Ref": "EsPassword" },
        "DataNode": { "Ref": "EsDataNode" }
      }
    }
  },
  "Outputs": {
    "EsInstanceId": {
      "Label": "Elasticsearch 实例 ID",
      "Value": { "Fn::GetAtt": ["EsInstance", "InstanceId"] }
    }
  }
}
```

要点：
- 四个必填属性 `Version`、`VSwitchId`、`Password`、`DataNode` 均经 `Ref` 引用已声明参数；`Password` 参数设 `NoEcho: true`；`DataNode` 用 Json 参数避免臆造嵌套子字段。
- `Outputs` 用 `{"Fn::GetAtt": ["EsInstance", "InstanceId"]}` 取已声明资源的合法属性；不得对参数或伪参数取属性。输出按 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 的约定定义 `Label`。
- 仅声明指定资源与输出，不主动补齐可选属性或默认值。
- 交付前以 `ValidateTemplate` 校验模板结构与引用，作为可验证约束；本地先回读并做 JSON 解析与逐项约束核对。校验通过不代表模板可直接部署，也不代表库存、权限或运行时健康已验证。

## 字段核实与查询顺序

- **截断字段**：`Password` 完整字符类别、`Version` 完整版本列表（“and so on”）、`InstanceChargeType` 完整 AllowedValues、`InstanceCategory` 的 `IS` 说明、`Description` 附加约束、`YMLConfig` 可配置项、`ZoneCount` 语义等在离线摘要中被截断或缺失，编写模板前查询官方 schema 确认。
- **嵌套 map/list**：`DataNode`、`KibanaNode`、`MasterNode`、`YMLConfig`（Instance）与 `Authentication`、`QuotaInfo`、`Network`、`PrivateNetwork`、`LogProConfiguration`（App）的子字段未在摘要给出，须查询官方 `GetResourceType` 获取完整属性路径，区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- **版本差异**：Instance 的 `Version` 与 App 的 `AppVersion` 枚举随产品演进变化，以目标官方 schema 为准。
- **查询顺序**：本页属性表 → 官方 ROS 资源文档（见「官方来源」）→ ROS `GetResourceType` 在线 schema（API 元数据工具以当前环境工具列表为准，调用形式 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<目标资源类型>"})`；部分环境中该工具名为 `aliyun_api_doc`，按其实际签名传 `product="ros"`、`action="GetResourceType"` 等参数；资源类型为全局资源，任意地域查询结果相同），或官方文档检索 `aliyun_doc_search`（ROS 类目 `category_id=28850`）。
- **查询错误分类与回退**：返回「input is invalid」类错误时属输入问题而非瞬时故障，应核对当前环境工具的实际签名与必填参数，修正输入后重试；`GetResourceType` 查询必须携带目标 `ResourceType`（按上文调用形式置于 `params`），不得为绕过错误丢弃必填参数。返回瞬时错误（如 “API metadata ... temporarily unavailable”、DNS 解析失败）时，短暂等待后对同一调用重试一次；仍失败则按瞬时失败报告并改用本页离线官方摘要，对未覆盖项标注「待核实」；不得把 API 判定为不支持，也不得凭记忆猜测必填性或返回值。
- **云端校验不可用时**：完成本地 JSON 解析与约束核对，并明确说明未执行云端校验，不得宣称已通过校验。

## 必要校验与易错点

- 交付前本地校验：确认 JSON 可解析；逐项核对用户指定的逻辑 ID、参数类型与 `NoEcho` 等元数据、`Ref`/`Fn::GetAtt` 表达式、必填属性、资源与输出集合；用户未授权改动的部分保持不变。
- 云端校验：可用时执行 ROS `ValidateTemplate`；校验/部署链路经由 `aliyun_api` / `ros_stack`，是否可用以当前环境工具列表为准——若仅提供 `aliyun_api_doc`、`aliyun_doc_search` 等文档/元数据查询工具而无执行入口，云端校验不可用，须完成本地核对并如实说明未执行云端校验，不得用文档工具冒充执行校验。临时不可用时按上文重试规则处理，仍失败则如实报告临时故障并说明未执行云端校验，不得把临时失败当作能力不支持。
- 摘要截断处勿臆断：`Version` 枚举非穷尽；`Password` 完整字符类别、`InstanceCategory` 的 `IS` 语义、`DeleteType` 各取值后果、`ZoneCount` 语义等以官方文档为准。
- 条件约束勿漏：`PrePaid` 时配套 `Period`/`PeriodUnit`；公网白名单以开通公网为前提；`MasterNode` 指定后才创建专有主节点。
- 区分输入与输出：`VSwitchId` 等字段同时是输入属性与返回属性，`Fn::GetAtt` 只能取返回属性清单中的名称；不得凭 API/SDK 参数名推断 ROS 属性层级。
- 本页知识仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::ElasticSearch::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearch-instance#concept-xsc-jmm-4fb
- `ALIYUN::ElasticSearchServerless::App`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-elasticsearchserverless-app

本页属性与约束摘自上述官方文档的离线摘要；摘要截断处以原文或 `GetResourceType` 实时查询为准。