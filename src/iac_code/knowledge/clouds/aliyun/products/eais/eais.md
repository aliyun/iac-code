# 弹性加速计算实例 EAIS（ROS 资源参考）

本页适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中声明 EAIS 实例、查询已有实例信息，以及编写相关输出与条件，覆盖主干资源 `ALIYUN::EAIS::Instance` 与数据源 `DATASOURCE::EAIS::Instance`。字段按 main_sha `25359345` 对应的资源定义与离线官方 `GetResourceType` 摘要核对，版本变化时以官方 Schema 复核，来源见文末。本页约束仅适用于上述两个 EAIS 资源类型，不得据此删除或改写模板中的其他资源。本页结论仅覆盖模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

本页同时覆盖绑定资源 `ALIYUN::EAIS::ClientInstanceAttachment`（将已有 EAIS 实例绑定到 ECS/ECI 客户端实例，见下方专节）；上文「两个 EAIS 资源类型」的覆盖范围相应扩展为本页三个资源类型，各类型约束仅适用于其自身。

## 导航

| 页面 | 用途 |
|------|------|
| [eais.md](knowledge://clouds/aliyun/products/eais/eais.md)（本页） | EAIS 资源属性、输出与约束 |
| [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md) | ROS 模板最佳实践：条件部署、常用函数、常用资源、Outputs |
| [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) | 参数规范：AssociationProperty、AssociationPropertyMetadata、Label、分组 |
| [index.md](knowledge://clouds/aliyun/products/index.md) | 产品知识与专题导航（产品归属不明时先查） |

字段级问题优先使用本页与随任务提供的离线官方摘要；仍无法确认时按「查找顺序与重试」查询在线元数据。

按问题类型选择入口，避免逐页翻找：

- 必填项、类型、枚举与可用输出属性：先看本页对应资源专节；不同资源的输出列表不可互相套用。
- 条件部署、常用函数与 Outputs 的通用写法：查 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 参数元数据（`AssociationProperty`、`AssociationPropertyMetadata`）、Label、分组与库存参数化：查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 产品归属不明：先查 [index.md](knowledge://clouds/aliyun/products/index.md)。
- 上述页面在当前环境不可读或链接失效时，不要凭链接标题推测其内容；退回本页已核实字段与随任务提供的离线官方摘要完成本地校验，其余按「查找顺序与重试」查询，并在交付说明中标注未核实部分。

## 资源与数据源概览

| 类型 | 用途 | 必填属性（Properties 下） |
|------|------|------|
| `ALIYUN::EAIS::Instance` | 创建一个 EAIS 实例 | `CreateWithNotebook`、`InstanceType`、`SecurityGroupId`、`VSwitchId` |
| `DATASOURCE::EAIS::Instance` | 按 `InstanceId` 查询单个已有 EAIS 实例；只读，不创建或修改资源 | `InstanceId` |
| `ALIYUN::EAIS::ClientInstanceAttachment` | 将已有 EAIS 实例绑定到已有 ECS 或 ECI 客户端实例；只建立绑定关系，不创建实例 | `ClientInstanceId`、`InstanceId` |

资源关系与取值来源：

- 数据源查询结果字段可被模板 Outputs 或其他资源通过 `Fn::GetAtt` 引用。数据源 `InstanceId` 有两种合法来源：查询堆栈外已有实例时由已声明参数经 `Ref` 提供；查询同模板新建实例时用 `Fn::GetAtt` 引用已声明 `ALIYUN::EAIS::Instance` 资源的 `InstanceId` 输出，该引用同时表达资源间依赖。若改用 `Ref` 引用实例资源，先核实该资源类型 `Ref` 的返回值语义再决定写法。
- `SecurityGroupId`、`VSwitchId` 取值为已有安全组、交换机 ID，可由调用方参数提供，也可引用同模板声明的网络资源（如 `ALIYUN::ECS::SecurityGroup`、`ALIYUN::ECS::VSwitch`，见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)「常用资源」）；不默认创建这些网络资源。
- 绑定/关联对象：两类资源的输出均含 `ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`，反映关联客户端实例信息；但已核实的离线摘要未给出将 EAIS 实例绑定到 ECS 等客户端实例的输入属性，仓库内也无对应资源 Schema。写入任何绑定配置前，必须先通过 ROS `GetResourceType` 或官方文档核实对应资源 Schema，不得凭输出字段名或 API/SDK 参数推断 ROS 属性层级，不得虚构绑定资源或字段。
- 绑定能力更新：随任务提供的离线官方摘要已核实绑定资源 `ALIYUN::EAIS::ClientInstanceAttachment`（必填输入 `ClientInstanceId`、`InstanceId`，字段、输出与完整示例见下方专节）。上一条「绑定输入未核实」的结论仅针对当时的摘要范围；基础绑定场景以该资源定义为准，其他未核实的绑定字段仍须先查官方 Schema 再写入，仍不得在 `ALIYUN::EAIS::Instance` 上虚构绑定字段。

## ALIYUN::EAIS::Instance：创建实例

必填属性（均位于该资源的 Properties 下）：

| 属性 | 类型 | 说明 |
|------|------|------|
| `CreateWithNotebook` | Boolean | `true` 时调用 `CreateEaiJupyter` 创建带 Notebook 的实例，`false` 时调用 `CreateEai`；创建路径由该布尔值决定，必填且须显式给出，不能写成字符串；经参数引用时参数 `Type` 使用 `Boolean` |
| `InstanceType` | String | EAIS 实例规格，与 ECS 规格是不同体系；摘要未枚举可取值，取值须按目标官方 Schema 或产品文档确认，不得虚构或套用 ECS 规格 |
| `SecurityGroupId` | String | 安全组 ID |
| `VSwitchId` | String | 交换机 ID |

可选属性（按需启用，业务模板中不主动补默认值）：

| 属性 | 类型 | 说明与启用条件 |
|------|------|------|
| `EnvironmentVar` | List | 实例初始化时设置环境变量；完整路径 `ALIYUN::EAIS::Instance.Properties.EnvironmentVar`，是列表而非配置对象，列表项结构未被摘要覆盖，写入前查官方 Schema，不得凭字段名推断子字段 |
| `InstanceName` | String | 实例名称 |
| `PaymentType` | String | 资源付费类型，`AllowedValues: ["PayAsYouGo"]`（按量付费），写入其他取值非法 |
| `ResourceGroupId` | String | 资源组 ID |

## DATASOURCE::EAIS::Instance：查询已有实例

| 属性 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `InstanceId` | String | 是 | 待查询的弹性加速实例 ID；合法来源见「资源与数据源概览」 |
| `RefreshOptions` | String | 否 | 堆栈更新时数据源的刷新策略，`AllowedValues: ["Always", "Never"]`；`Never` 表示堆栈更新时不刷新，完整语义以官方文档为准；默认值离线摘要未给出，需要时查官方 Schema；仅在需要控制堆栈更新刷新行为时写入 |

数据源只读：声明它不会创建 EAIS 实例，不要把它当作创建资源使用；查询结果供 Outputs 或模板内其他资源引用。

## ALIYUN::EAIS::ClientInstanceAttachment：绑定客户端实例

用于将已有 EAIS 实例绑定到已有 ECS 或 ECI 客户端实例。该资源只建立绑定关系，不创建 EAIS 实例，也不创建客户端实例；创建 EAIS 实例仍用 `ALIYUN::EAIS::Instance`。本节约束仅适用于该资源类型，不得据此删除或改写模板中的其他资源。

必填属性（均位于该资源的 Properties 下，离线官方摘要已核实）：

| 属性 | 类型 | 说明 |
|------|------|------|
| `ClientInstanceId` | String | 绑定到 EAIS 实例的 ECS 或 ECI 客户端实例 ID；必填 |
| `InstanceId` | String | EAIS 实例 ID；必填 |

- 取值来源：两个 ID 均可由调用方通过已声明 String 参数经 `Ref` 提供；绑定同模板新建的 EAIS 实例时，`InstanceId` 也可用 `Fn::GetAtt` 引用已声明 `ALIYUN::EAIS::Instance` 资源的 `InstanceId` 输出，该引用同时表达资源间依赖。
- 离线摘要仅核实上述两个必填输入；其他可选属性与其他部署模式的条件必选项未核实，写入前必须查询目标官方 Schema（`GetResourceType`，见「查找顺序与重试」），不得凭输出字段名或 API/SDK 参数推断 ROS 属性层级。
- 可用输出属性（`Fn::GetAtt`）仅 `ClientInstanceId`、`InstanceId`、`VSwitchId` 三项，与 `ALIYUN::EAIS::Instance` / `DATASOURCE::EAIS::Instance` 的输出列表不同，不得混用。`VSwitchId` 是已核实输出属性，用 `Fn::GetAtt` 获取；摘要未将其列为输入属性，不要写入 Properties，其具体返回语义摘要未展开，需要精确语义时查官方文档。
- 官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment

### 完整示例：调用方提供实例 ID，输出返回 VSwitchId

适用条件：EAIS 实例与 ECS/ECI 客户端实例均已存在，两个 ID 均由调用方在调用时提供；模板只声明绑定关系并返回绑定资源的 `VSwitchId`，不创建实例或网络资源，也不设默认值。例中逻辑 ID `Primary`、参数名 `PrimaryClientInstanceId`、`PrimaryInstanceId` 与输出名 `PrimaryResult` 为本公开示例的指定命名；实际生成时用户指定的命名须逐字保留，不得改用本例名称。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryClientInstanceId": { "Type": "String" },
    "PrimaryInstanceId": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::EAIS::ClientInstanceAttachment",
      "Properties": {
        "ClientInstanceId": { "Ref": "PrimaryClientInstanceId" },
        "InstanceId": { "Ref": "PrimaryInstanceId" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "VSwitchId"] }
    }
  }
}
```

输入与输出说明：两个参数均为 `String` 且不设 `Default`，由调用方提供；`ClientInstanceId`、`InstanceId` 分别经 `Ref` 引用对应参数；输出 `PrimaryResult` 的值为 `{"Fn::GetAtt": ["Primary", "VSwitchId"]}`，返回绑定资源的 `VSwitchId`。本例仅含上述资源、属性与输出，未声明条件。

### 条件控制与输出引用（局部片段）

需要按环境开关控制是否创建绑定与是否返回输出时，在 Conditions 中声明条件，并在资源与输出上同时通过 `Condition` 引用已声明的条件名。下例为局部片段（非完整模板），尖括号为占位符，条件名、参数名、逻辑 ID 与环境字面量均以用户指定为准：

```json
{
  "Parameters": {
    "<环境参数名>": { "Type": "String", "AllowedValues": [ "<环境值1>", "<环境值2>" ] },
    "<客户端实例ID参数名>": { "Type": "String" },
    "<EAIS实例ID参数名>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [ { "Ref": "<环境参数名>" }, "<环境字面量>" ] }
  },
  "Resources": {
    "<绑定资源逻辑ID>": {
      "Type": "ALIYUN::EAIS::ClientInstanceAttachment",
      "Condition": "<条件名>",
      "Properties": {
        "ClientInstanceId": { "Ref": "<客户端实例ID参数名>" },
        "InstanceId": { "Ref": "<EAIS实例ID参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<绑定资源逻辑ID>", "VSwitchId"] }
    }
  }
}
```

- `Fn::Equals` 第一操作数为已声明参数的 `Ref`，第二操作数为对应环境字面量，顺序不得颠倒；环境参数按任务要求声明为必填 String，任务指定 `AllowedValues` 时按指定顺序写入。
- 任务要求为环境参数的每个候选值声明条件时，即使某些条件未被任何资源或输出引用，也逐项写入 Conditions，并逐项核对函数与操作数顺序。
- `Condition` 只能引用 Conditions 中已声明的条件名；条件为假时，资源不创建、输出不返回。输出应与其引用的资源使用同一条件，避免条件为假时引用未创建的资源。条件部署的通用写法另见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 条件控制不改变绑定资源的必填要求：条件为真时 `ClientInstanceId`、`InstanceId` 仍须齐全且取值合法。
- 片段中的 `Parameters` 与 `Conditions`、`Resources`、`Outputs` 属于同一模板：环境参数为必填 `String`、不设 `Default`，`AllowedValues` 按任务指定的顺序列出全部候选值；两个实例 ID 参数同为 `String` 且不设 `Default`，由调用方在调用时提供。`Ref` 只能指向这里已声明的参数，落地时不得留下未声明的占位符引用。
- 片段省略了模板头，写成完整模板时须补 `"ROSTemplateFormatVersion": "2015-09-01"`，并把全部尖括号占位符替换为用户指定的名称与取值。本页只核实「参数 `Ref` 与环境字面量」这一 `Fn::Equals` 比较写法；其他操作数形式未在离线摘要覆盖，需要时按「查找顺序与重试」查 ROS 官方函数文档，不得凭记忆扩展。

## 可用输出属性（Fn::GetAtt）

按官方摘要，`ALIYUN::EAIS::Instance` 与 `DATASOURCE::EAIS::Instance` 的可用输出属性列表一致：

`ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType`、`CreateTime`、`InstanceId`、`InstanceName`、`InstanceType`、`JupyterUrl`、`ResourceGroupId`、`SecurityGroupId`、`VSwitchId`、`ZoneId`

- 通过 `Fn::GetAtt` 获取，例如 `{"Fn::GetAtt": ["<资源逻辑ID>", "ZoneId"]}`；被取属性的目标必须是已声明资源（含数据源资源），属性名必须在上表内。
- 已核实的输出列表不含 `Status`；不要凭 API/SDK 响应字段推断 ROS 输出属性。
- `Client*` 输出存在不代表模板已配置绑定；绑定属性须先核实（见概览）。
- `ALIYUN::EAIS::ClientInstanceAttachment` 的输出列表与上述两类不同，仅 `ClientInstanceId`、`InstanceId`、`VSwitchId`，见其专节。

## 典型场景与最短局部示例

场景：在同一模板中用 `ALIYUN::EAIS::Instance` 声明新实例，用 `DATASOURCE::EAIS::Instance` 查询实例信息，并在 Outputs 返回查询结果字段。下例仅展示结构，尖括号为占位符，实际逻辑 ID 与取值以用户指定为准（非完整模板）：

```json
{
  "Resources": {
    "<创建实例逻辑ID>": {
      "Type": "ALIYUN::EAIS::Instance",
      "Properties": {
        "CreateWithNotebook": false,
        "InstanceType": "<实例规格>",
        "SecurityGroupId": "<安全组ID>",
        "VSwitchId": "<交换机ID>"
      }
    },
    "<查询实例逻辑ID>": {
      "Type": "DATASOURCE::EAIS::Instance",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<创建实例逻辑ID>", "InstanceId"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<查询实例逻辑ID>", "ZoneId"] }
    }
  }
}
```

- 属性值由调用方提供时，将各属性改为 `Ref` 对应已声明参数（`CreateWithNotebook` 对应 `Boolean` 参数，其余对应 `String` 参数）。
- 查询堆栈外已有实例时，把数据源的 `InstanceId` 改为 `{ "Ref": "<实例ID参数名>" }`。
- 需要按环境开关控制创建、查询与输出时，在 Conditions 中用 `Fn::Equals` 定义条件（第一操作数为参数 `Ref`，第二操作数为对应字面量），并在资源与输出上通过 `Condition` 引用已声明的条件名；条件部署与 Label 等通用写法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 通用引用、命名与模板编写规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分必须保留。
- 任务或用户明确指定的引用写法优先于本页示例：即使本页示例使用另一种同样有效的写法，也按任务逐项核对 `template.json` 中 `Ref` / `Fn::GetAtt` 的目标、属性名与输出表达式，不得改写为本页示例写法。
- `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，须分别核对，不得合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `EnvironmentVar`、`InstanceName`、`ResourceGroupId`、`RefreshOptions`）可按启用条件介绍，是否写入以用户要求为准。
- 用户文字明确指定的资源模式、版本或规格须显式写入对应 ROS 属性，即使等于服务默认值。
- EAIS 资源类型约束只适用于本页两个资源类型，不据此删除或改写既有模板中的非目标资源。
  - 本页已新增 `ALIYUN::EAIS::ClientInstanceAttachment`，上一条「两个资源类型」相应扩展为本页覆盖的三个资源类型；各类型约束仅适用于其自身。
- 参数元数据 `AssociationProperty`、`AssociationPropertyMetadata` 位于 Parameters 下对应参数的定义内，不写在资源 Properties 中，只按任务指定的字段和值填写；参数规范细节见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 已核实的常用参数关联（template-parameters.md 高频参考表）：安全组 ID 参数用 `ALIYUN::ECS::SecurityGroup::SecurityGroupId`，交换机 ID 参数用 `ALIYUN::VPC::VSwitch::VSwitchId`；EAIS `InstanceType` 不得借用 `ALIYUN::ECS::Instance::InstanceType`，EAIS 规格与 Boolean 参数的专用 AssociationProperty 未在现有知识中核实，需要时查官方 ROS 文档确认。
- 库存相关参数（如 EAIS `InstanceType`）必须参数化，不设 Default 和 AllowedValues，部署前通过可用性查询确定（见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)）。
- 任务必需但未确认的字段，先查询目标官方 Schema（见「查找顺序与重试」）；无法确认时在交付说明中写明未确认状态与查询目标，不得猜测取值或能力。

## 查找顺序与重试

1. 本页已覆盖的必填项、枚举与输出属性直接采用，无需联网查询。
2. 未覆盖的字段、列表项结构或版本差异：查官方 Schema `GetResourceType`（ROS：`product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<类型>"}`），使用当前环境可用的 API 工具（`aliyun_api` 或元数据工具 `aliyun_api_doc`）。
3. 文档检索用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不足时 `web_fetch` 本页末尾的来源 URL。
4. 临时性失败（如 “temporarily unavailable”、DNS 解析失败）：短等待后对同一调用重试一次；仍失败则按临时故障处理，改用本页已核实字段或随任务提供的离线摘要完成本地校验，并在交付说明中写明未核实部分。不要据此判定 API 或资源类型不受支持，也不要凭记忆补写未核实字段；文档搜索出现网络失败时直接使用离线官方知识，不反复重试网络。
5. 工具选择：判断「字段是否存在、类型、必填性、枚举、可用输出属性」以结构化 Schema（`GetResourceType`）为准；解释语义、取值范围与使用限制用文档检索。同一字段两者不一致时以目标资源类型的 Schema 为准，并在交付说明中记录差异，不得取两者并集。
6. 先区分错误性质再决定重试：资源类型不存在、`ResourceType` 拼写错误、`product`/`action`/参数名不合法等确定性错误不重试，先核对调用参数与类型全名（`ALIYUN::EAIS::Instance`、`ALIYUN::EAIS::ClientInstanceAttachment`、`DATASOURCE::EAIS::Instance`）；只有临时性故障才按第 4 条重试一次。工具不可用或无网络权限时同样按第 4 条降级处理，不反复重试，也不凭记忆补写未核实字段。

## 必要校验与易错点

离线校验清单：

1. 模板写入后回读，验证为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. `ALIYUN::EAIS::Instance` 的四个必填属性齐全且类型匹配（`CreateWithNotebook` 为 Boolean）；`DATASOURCE::EAIS::Instance` 的 `InstanceId` 已提供。
3. 枚举合法：`PaymentType` 仅 `PayAsYouGo`；`RefreshOptions` 仅 `Always`、`Never`。
4. `Fn::GetAtt` 的属性名在对应资源或数据源的可用输出列表内，且目标是已声明资源；`Ref` 目标为已声明资源、已声明参数或支持的伪参数。
5. 资源与输出上的 `Condition` 名已在 Conditions 中声明；`Fn::Equals` 操作数为参数 `Ref` 与字面量。
6. 用户指定的逻辑 ID、参数名与引用表达式逐项保留，未被改名或替换。
7. `ALIYUN::EAIS::ClientInstanceAttachment` 的 `ClientInstanceId`、`InstanceId` 均已提供且为 String 值或 String 参数引用；对其 `Fn::GetAtt` 的属性名仅限 `ClientInstanceId`、`InstanceId`、`VSwitchId`。
8. 条件模板另核对：任务要求为环境参数的每个 `AllowedValues` 候选值声明条件时，逐项核对条件齐全（即使未被资源或输出引用）；按本页环境开关写法，`Fn::Equals` 操作数顺序为「参数 `Ref` 在前、环境字面量在后」；资源与引用它的输出使用同一条件；模板中无残留占位符或未声明的引用目标。

易错点：

- `CreateWithNotebook` 是布尔必填项，不能省略或写成字符串。
- `ZoneId` 是输出属性而非输入属性，不要写入 Properties。
- 数据源不是创建资源；`InstanceId` 必填，缺失即不合法。
- `EnvironmentVar` 是 list，列表项结构未核实前不要写入子字段。
- 不要把 `CreateEai` / `CreateEaiJupyter` 的 API 参数当作 ROS 属性；ROS 层级以 `GetResourceType` 为准。
- 不要凭 API/SDK 响应字段推断输出属性（如 `Status` 不在已核实输出列表内）。
- `ALIYUN::EAIS::ClientInstanceAttachment` 只建立绑定关系，不创建 EAIS 实例；两个必填属性均为 String，不能省略，也不要把 `ALIYUN::EAIS::Instance` 的创建属性（如 `InstanceType`、`CreateWithNotebook`）移入它的 Properties。
- 绑定资源的输出列表与 `ALIYUN::EAIS::Instance` 不同，不要把 `ZoneId`、`JupyterUrl` 等实例输出套用到绑定资源；其 `VSwitchId` 是输出属性，用 `Fn::GetAtt` 获取，不要当作已核实输入写入 Properties。

## 校验边界

离线校验覆盖：JSON 可解析、必填/枚举/属性依赖核对、`Ref` / `Fn::GetAtt` 目标核对、用户指定内容的保留核对。离线校验通过不代表库存、权限、部署或运行时健康已验证；交付说明中不得作此类宣称。

## 未覆盖字段与官方来源

以下内容当前摘要未覆盖，写入前须查询目标官方 Schema 或官方文档：

- `InstanceType` 的可取值列表；
- `EnvironmentVar` 列表项结构；
- `JupyterUrl` 的返回条件；
- `RefreshOptions` 的默认值；
- EAIS 实例与 ECS 等客户端实例的绑定属性。
  - 更新：基础绑定能力已由 `ALIYUN::EAIS::ClientInstanceAttachment` 核实（必填输入 `ClientInstanceId`、`InstanceId`，输出见专节）；超出已核实范围的其他绑定字段仍须查询官方 Schema。
- `ALIYUN::EAIS::ClientInstanceAttachment` 的其他可选属性与其他部署模式的条件必选项。

来源（离线官方知识，URL 记录出处）：

- `ALIYUN::EAIS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance
- `DATASOURCE::EAIS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance
- `ALIYUN::EAIS::ClientInstanceAttachment`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-clientinstanceattachment

字段核对基准：main_sha `25359345` 对应的资源定义与上述 `GetResourceType` 属性摘要。
