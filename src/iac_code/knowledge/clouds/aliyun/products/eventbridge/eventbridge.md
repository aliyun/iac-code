# 事件总线 EventBridge ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/eventbridge/eventbridge.md`。适用于在阿里云 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）中编写与校验 `ALIYUN::EventBridge::Rule`（事件规则）与 `ALIYUN::EventBridge::Connection`（连接配置）。字段与约束依据官方 ROS 资源文档及 `GetResourceType` 属性摘要核对（来源见文末）。本页仅覆盖模板生成与离线校验知识，不宣称库存、权限、部署能力或运行时健康已验证。

本页同时覆盖 `ALIYUN::EventBridge::ApiDestination`（API 端点目标，见对应小节与完整示例）：依托既有 `Connection` 创建 API 端点目标，字段与约束依据同一离线官方摘要核对（来源见文末）。下文提及“两个资源/两资源”的表述指原有的 `Rule` 与 `Connection`；`ApiDestination` 的类型约束以其小节为准。

## 导航

- [资源关系与依赖](#资源关系与依赖)
- [事件规则 ALIYUN::EventBridge::Rule](#事件规则-aliyuneventbridgerule)
- [连接配置 ALIYUN::EventBridge::Connection](#连接配置-aliyuneventbridgeconnection)
- [API 端点目标 ALIYUN::EventBridge::ApiDestination](#api-端点目标-aliyuneventbridgeapidestination)
- [典型场景与最短示例](#典型场景与最短示例)
- [通用命名与引用规则](#通用命名与引用规则)
- [模板编写通用约束](#模板编写通用约束)
- [离线校验清单](#离线校验清单)
- [查询顺序与重试指引](#查询顺序与重试指引)
- [官方来源与未覆盖字段](#官方来源与未覆盖字段)

相关页面（共享 Wiki，绝对 `knowledge://` 地址）：

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、资源引用与 `DependsOn`、常用函数、Outputs 规范。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、Label、参数分组（ROS/Terraform 共用）。
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查此页。

## 资源关系与依赖

- `Rule` 的 `Properties.EventBusName` 使用已存在的事件总线名称，通常由调用方通过字符串参数传入。ROS 的 EventBridge 资源目录当前未列出原生事件总线类型。若同栈已有经过核实的资源能够创建事件总线并返回总线名称，可用 `Ref` 或 `Fn::GetAtt` 取对应返回值并建立隐式依赖。
- `Rule` 通过 `Properties.FilterPattern` 定义事件模式进行匹配，并把命中的事件投递到 `Properties.Targets` 定义的目标；`Targets` 为列表，长度 1–5 项。列表项内部字段结构未在离线摘要中展开，填写前按官方资源文档/schema 核实，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 跨账号或外部投递等需要专用网络连通或认证配置的场景，先声明 `Connection` 提供网络（`NetworkParameters`，必填）与认证（`AuthParameters`，可选）配置，再在规则的目标配置中关联其连接名称；否则省略该资源。`Targets` 列表项引用 `Connection` 的具体字段路径未在离线摘要中给出，须查询官方 schema 确认后再写入。
- `ApiDestination` 依托既有 `Connection`：`Properties.ConnectionName` 填写连接配置名称（长度 2–127 字符），该连接须先于 API 端点目标存在（调用方已有连接，或同一模板中先行声明的 `Connection` 资源；同模板时可用 `Fn::GetAtt` 取该 `Connection` 资源的 `ConnectionName` 输出形成隐式依赖，`Connection` 的 `Ref` 返回值未核实，见其小节）。网络与认证配置由所引用的 `Connection` 提供，`ApiDestination` 自身不含网络/认证配置字段。如需将 API 端点目标用作规则投递目标，`Rule.Targets` 列表项引用它的具体字段路径未在离线摘要中给出，写入前查询官方 schema 确认。
- 依赖方向：先有事件总线与（如需）连接配置，再创建引用它们的规则；模板中通过 `Ref`/`Fn::GetAtt` 引用建立依赖，隐式引用无法表达的顺序关系用 `DependsOn` 声明（见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 事件规则 ALIYUN::EventBridge::Rule

用途：在指定事件总线上创建事件规则，按事件模式匹配事件并路由到目标服务。属性均位于 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.EventBusName` | string | 事件总线名称 |
| `Properties.RuleName` | string | 事件规则名称 |
| `Properties.FilterPattern` | map | JSON 格式事件模式；支持的模式类型为 `stringEqual` 与 `stringExpression`；每个字段可包含的匹配值数量有上限（离线摘要截断，具体数值以官方文档/schema 为准） |
| `Properties.Targets` | list | 事件投递目标列表；Length Min 1、Max 5；列表项内部字段须查询官方文档 |

可选属性（仅在用户要求或条件必填时写入）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.Description` | string | 规则描述 |
| `Properties.Status` | string | 枚举：`ENABLE`（启用，默认状态）、`DISABLE`（停用）；用户未要求时不主动写入默认值 |

`Fn::GetAtt` 可用输出属性：`EventBusName`、`RuleARN`、`RuleName`。

## 连接配置 ALIYUN::EventBridge::Connection

用途：创建连接配置，为事件投递提供网络与认证配置。属性均位于 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.ConnectionName` | string | 连接配置名称，长度 2–127 字符 |
| `Properties.NetworkParameters` | map | 网络配置数据结构；子字段未在离线摘要中展开，填写前查询官方 schema |

可选属性：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.AuthParameters` | map | 认证数据结构；目标需要鉴权时启用；子字段须查询官方 schema 确认 |
| `Properties.Description` | string | 连接配置描述，最长 255 字符 |

`Fn::GetAtt` 可用输出属性：`AuthParameters`、`ConnectionName`、`CreateTime`、`Description`、`NetworkParameters`。

注意：

- 两资源的输出属性集合不同（如 `RuleARN` 仅属于 `Rule`），不可跨资源混用；未列入官方摘要的属性名不得当作已核实字段写入模板，需要时先查询官方 schema。
- 两类资源的 `Ref` 返回值未在本页离线摘要中核实，需要时按官方文档确认。

## API 端点目标 ALIYUN::EventBridge::ApiDestination

用途：依托既有连接配置（`Connection`）创建 API 端点目标，保存事件投递到外部 HTTP API 时使用的端点配置；网络与认证能力由所引用的连接提供，`ApiDestination` 自身不含网络/认证配置字段。属性均位于 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.ApiDestinationName` | string | API 端点目标名称，长度 2–127 字符 |
| `Properties.ConnectionName` | string | 连接配置名称，长度 2–127 字符；须指向已存在的 `Connection` |
| `Properties.HttpApiParameters` | map | API 端点配置对象，包含下列两个必填属性 |

端点配置的子属性：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.HttpApiParameters.Endpoint` | string | 必填，API 端点的接入地址，最多 127 字符 |
| `Properties.HttpApiParameters.Method` | string | 必填，取值为 `GET`、`POST`、`HEAD`、`DELETE`、`PUT` 或 `PATCH` |

可选属性（仅在用户要求或条件必填时写入）：

| 属性路径 | 类型 | 约束与说明 |
| --- | --- | --- |
| `Properties.Description` | string | API 端点目标描述，不超过 255 字符 |

`Fn::GetAtt` 可用输出属性：`ApiDestinationName`、`ConnectionName`、`CreateTime`、`Description`、`HttpApiParameters`。其输出集合与 `Rule`、`Connection` 不同，即使属性同名（如 `ConnectionName`），`Fn::GetAtt` 的首元素也必须是对应已声明资源的逻辑 ID，不可跨资源混用。`Ref` 返回值未在离线摘要中核实，需要时按官方文档确认。

场景与环境条件：调用方已有一条连接配置（预先创建，或按上节 `Connection` 在同一模板中先行声明），在其上创建 API 端点目标；连接配置的网络/认证配置须满足目标 API 要求，本页不验证云端连通性、权限、库存或部署结果。名称、连接名与端点配置由调用方参数传入：`ApiDestinationName`、`ConnectionName` 绑定 String 参数；`HttpApiParameters` 为 map，可绑定 `Type` 为 `Json` 的参数用 `Ref` 整体传入。若连接由同一模板声明，可用 `Fn::GetAtt` 获取该 `Connection` 资源的 `ConnectionName` 输出传入，形成隐式依赖（`Connection` 的 `Ref` 返回值未核实，见上节）；引用方式以用户指定为准。涉及敏感端点/认证相关配置时，按调用方要求在对应参数定义内设置 `NoEcho: true`，不在模板中固化明文。

完整 ROS 示例（本示例的逻辑 ID、参数名与输出名为给定约定，须逐字保留；所有参数由调用方提供，无默认值）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryApiDestinationName": {
      "Type": "String"
    },
    "PrimaryConnectionName": {
      "Type": "String"
    },
    "PrimaryHttpApiParameters": {
      "Type": "Json",
      "NoEcho": true
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::EventBridge::ApiDestination",
      "Properties": {
        "ApiDestinationName": {
          "Ref": "PrimaryApiDestinationName"
        },
        "ConnectionName": {
          "Ref": "PrimaryConnectionName"
        },
        "HttpApiParameters": {
          "Ref": "PrimaryHttpApiParameters"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "ConnectionName"
        ]
      }
    }
  }
}
```

示例说明：

- `PrimaryApiDestinationName`（String）经 `Ref` 绑定 `Properties.ApiDestinationName`；`PrimaryConnectionName`（String）经 `Ref` 绑定 `Properties.ConnectionName`，取值须指向已存在的连接配置；`PrimaryHttpApiParameters`（Json，`NoEcho: true`，创建或查看资源栈时遮罩该参数值）经 `Ref` 绑定 `Properties.HttpApiParameters`，调用方提供含 `Endpoint` 和 `Method` 的 JSON 对象。
- 输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "ConnectionName"]}`，返回该 API 端点目标绑定的连接配置名称，可在部署后核对绑定关系；其余可检查输出见上方 `Fn::GetAtt` 列表。
- 适用条件：连接配置已存在且其网络/认证配置满足目标 API 要求。本示例仅用于模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。若用户要求条件化创建，资源须带 `Condition`，引用该资源的输出带相同条件（见“模板编写通用约束”）；本示例未要求条件，故不声明 `Conditions`。

## 典型场景与最短示例

场景：调用方提供总线名、事件模式、规则名与目标列表，在已有事件总线上创建一条规则，按 `FilterPattern` 匹配事件并路由到 `Targets`，输出规则 ARN。四个必填属性均用 `Ref` 绑定调用方参数；map/list 属性（`FilterPattern`、`Targets`、`NetworkParameters`）可绑定 `Type` 为 `Json` 的参数，用 `Ref` 整体传入 JSON 值，也可内联 JSON。仅当目标为跨账号/外部投递且需要网络与鉴权配置时，先声明 `Connection` 再在目标中关联（关联字段以官方 schema 为准），否则省略。

占位符示例（逻辑 ID 与参数名以用户指定为准，逐字保留；占位符不是实际 ID 或合法取值）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<EventBusNameParam>": { "Type": "String" },
    "<FilterPatternParam>": { "Type": "Json" },
    "<RuleNameParam>": { "Type": "String" },
    "<TargetsParam>": { "Type": "Json" }
  },
  "Resources": {
    "<RuleLogicalId>": {
      "Type": "ALIYUN::EventBridge::Rule",
      "Properties": {
        "EventBusName": { "Ref": "<EventBusNameParam>" },
        "FilterPattern": { "Ref": "<FilterPatternParam>" },
        "RuleName": { "Ref": "<RuleNameParam>" },
        "Targets": { "Ref": "<TargetsParam>" }
      }
    }
  },
  "Outputs": {
    "<OutputName>": {
      "Value": { "Fn::GetAtt": ["<RuleLogicalId>", "RuleARN"] }
    }
  }
}
```

需要连接配置时的最短局部片段（`ConnectionName` 绑定 String 参数、`NetworkParameters` 绑定 Json 参数；子字段按官方 schema 填写）：

```json
{
  "Resources": {
    "<ConnectionLogicalId>": {
      "Type": "ALIYUN::EventBridge::Connection",
      "Properties": {
        "ConnectionName": { "Ref": "<ConnectionNameParam>" },
        "NetworkParameters": { "Ref": "<NetworkParametersParam>" }
      }
    }
  }
}
```

可在模板中验证的输出（均经 `Fn::GetAtt` 获取，见各资源小节）：`Rule` 的 `EventBusName`、`RuleARN`、`RuleName`；`Connection` 的 `AuthParameters`、`ConnectionName`、`CreateTime`、`Description`、`NetworkParameters`。`NoEcho: true` 等参数元数据仅在调用方明确要求时写入对应参数定义内。

依托既有连接创建 `ApiDestination` 的完整 JSON 示例、输入说明与可检查输出见 [API 端点目标 ALIYUN::EventBridge::ApiDestination](#api-端点目标-aliyuneventbridgeapidestination)。

## 通用命名与引用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 的合法目标：已声明资源的逻辑 ID、已声明的参数名、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性（见各资源可用输出属性列表）；参数与伪参数不能作为被取属性的资源。
- 以上两条引用规则分别适用，不得合并为同一组合法目标。
- 用户明确给出引用表达式时，按其写法逐项核对；即使知识库示例使用另一种有效写法，也按用户约束输出。

## 模板编写通用约束

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `Rule` 的 `Status` 默认 `ENABLE`，用户未要求时不写入）；可以介绍常用可选能力及其启用条件，但是否写入以用户要求为准。
- 用户以文字明确指定的模式、版本或规格须落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户指定的命名及未授权改动的部分必须保留。
- 敏感配置（如网络/认证参数）可由调用方通过参数传入（必要时 `NoEcho: true`），资源属性用 `Ref` 引用，不在模板中固化明文或具体取值。
- `AssociationProperty`、`AssociationPropertyMetadata` 等参数元数据位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 环境/开关选择类需求可用 `Conditions` + `Fn::Equals`（比较参数 `Ref` 与字面值）控制资源是否创建；资源带 `Condition` 时，引用该资源的输出应带相同条件，避免条件不成立时引用未创建的资源；模式见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) 条件部署节。
- 本页未覆盖、被截断或存在版本差异的字段（如 `Targets` 列表项结构及其引用 `Connection` 的方式、`FilterPattern` 每字段取值上限、`NetworkParameters`/`AuthParameters` 内部结构、事件总线资源类型），在模板需要填写时查询目标官方 schema；无法确认时在交付说明中注明，不得臆造。
- 本页资源类型约束仅适用于上述两个资源，不据此删除模板中既有的其他资源。
- 上一条按资源适用的原则同样适用于本页的 `ALIYUN::EventBridge::ApiDestination` 小节：各资源的字段约束仅约束对应资源，不推广为其他资源或产品的全局限制。

## 离线校验清单

- 模板可解析为合法 JSON，含 `ROSTemplateFormatVersion: "2015-09-01"`；资源类型拼写正确。
- 必填属性齐全：`Rule` 的 `EventBusName`、`FilterPattern`、`RuleName`、`Targets`；`Connection` 的 `ConnectionName`、`NetworkParameters`。
- 取值约束：`Targets` 列表长度 1–5；`ConnectionName` 长度 2–127；`Connection` 的 `Description` 不超过 255 字符；`Status` 仅取 `ENABLE`/`DISABLE`。
- 涉及 `ApiDestination` 时必填属性齐全：`ApiDestinationName`、`ConnectionName`、`HttpApiParameters`；`ApiDestinationName` 与 `ConnectionName` 长度均为 2–127 字符，`Description`（如写入）不超过 255 字符；`ConnectionName` 指向的连接配置须已存在或在同一模板中先行创建；`HttpApiParameters` 包含 `Endpoint` 和 `Method`，绑定参数时参数 `Type` 为 `Json`，调用方要求隐藏敏感值时该参数定义内带 `NoEcho: true`。
- 引用复核：每个 `Ref` 指向已声明资源、已声明参数或支持的伪参数；每个 `Fn::GetAtt` 的首元素为已声明资源，属性名在该资源可用输出列表内，不跨资源混用输出属性。
- map/list 属性绑定 `Json` 参数时核对参数 `Type`；资源带 `Condition` 时核对引用其的输出携带相同条件；用户指定的逻辑 ID、参数名与参数元数据逐项回读核对。
- 运行环境提供 `aliyun_api` 工具时，可调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 做官方模板校验（`TemplateURL` 支持本地文件路径）；校验失败时分析错误原因，必要时查 `GetResourceType` schema，修复后重试，最多 5 轮。离线环境按本清单逐项核对。
- 本页仅覆盖模板生成与离线校验，不验证云端部署效果。

## 查询顺序与重试指引

1. 先读本页，按资源分别核对类型、必填字段、约束与输出；任务如随附官方离线摘要，一并核对。通用模板写法（条件部署、常用函数、资源引用、Outputs）查 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数元数据规范查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
2. 字段未覆盖、摘要截断或存在版本差异时，用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})` 获取目标资源 schema；ROS 资源类型是全局资源，任一地域查询结果相同，不要遍历地域。用法仍不明确时用 `aliyun_doc_search`（ROS 传 `category_id=28850`）搜索官方文档，摘要不够再用 `web_fetch` 获取完整文档；文末来源 URL 仅记录出处，编辑时不做网络抓取。
3. ROS/GetResourceType 元数据临时不可用时，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败并把相关字段标记为未确认，不得据此判定 API 不受支持或改用臆测字段。
4. 文档搜索或网页抓取出现 DNS/网络临时失败时，按临时网络故障处理，可回退离线知识并说明未核实项，避免反复重试。

## 官方来源与未覆盖字段

- `ALIYUN::EventBridge::Rule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-rule#concept-d3f5f14
- `ALIYUN::EventBridge::Connection`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-connection
- `ALIYUN::EventBridge::ApiDestination`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eventbridge-apidestination

- [EventBridge ROS 资源目录](https://help.aliyun.com/zh/ros/developer-reference/eventbridge/)

本页字段、约束与输出依据随任务提供的离线官方摘要（ROS 资源目录与 GetResourceType 属性摘要）。离线摘要未展开的内容（`Targets` 列表项字段及其引用 `Connection` 的方式、`FilterPattern` 每字段取值上限的具体数值、`NetworkParameters`/`AuthParameters` 内部结构、事件总线资源类型与属性、两资源的 `Ref` 返回值）在需要填写时应查询上述官方页面或 ROS/GetResourceType；无法确认时在交付说明中注明，不写入未经核实的参数值、部署能力或云端效果。

`ApiDestination` 的 `Ref` 返回值未在资源文档中说明，需要填写时查询上述官方页面或 ROS/GetResourceType；无法确认时在交付说明中注明，不写入未经核实的参数值。
