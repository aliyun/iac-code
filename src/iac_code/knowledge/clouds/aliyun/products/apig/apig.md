# 云原生API网关（APIG）ROS 参考

本页覆盖阿里云 ROS 中云原生API网关（APIG）的服务资源 `ALIYUN::APIG::Service` 与服务数据源 `DATASOURCE::APIG::Service`，说明用途、属性约束、依赖写法、输出字段、易错差异与典型场景，适用于模板生成与离线校验。字段、必填项、枚举与输出属性以官方 ROS 资源文档及 GetResourceType 属性摘要的离线内容为准（来源见文末）；其他 APIG 资源类型（如网关实例本身）未在本材料中核实，使用前查询官方文档或 GetResourceType。本页知识路径：`knowledge://clouds/aliyun/products/apig/apig.md`。本页仅支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

本页同时覆盖插件资源 `ALIYUN::APIG::Plugin`：在已有云原生API网关实例下引用已有插件类创建插件，必填 `GatewayId` 与 `PluginClassId`，可用输出属性含 `PluginId`（属性约束、输出与完整 JSON 示例见下文对应章节，依据官方 ROS 资源文档及 GetResourceType 属性摘要的离线内容，来源见文末）。上文“其他 APIG 资源类型未核实”的说明对 `ALIYUN::APIG::Plugin` 不再适用，网关实例本身等其余未覆盖类型仍按该说明处理。

## 导航与查询顺序

相关 Wiki（共享页）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（ROS 模板最佳实践与校验/部署链路，生成模板前必读）；[产品导航](knowledge://clouds/aliyun/products/index.md)（产品归属与相关专题）；[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（模板参数规范：AssociationProperty、Label、分组）。

1. 先读本页获取资源关系、必填项与条件约束。
2. 任务必需但本页未覆盖或描述截断的字段（清单见文末），查官方 schema：GetResourceType 属性摘要（ResourceType 分别为 `ALIYUN::APIG::Service`、`DATASOURCE::APIG::Service`）或官方资源文档。skill 给出的调用式为 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`，仅在当前工具列表提供 `aliyun_api` 时使用；若只提供 `aliyun_api_doc` 等元数据接口，改用实际可用的工具，不要调用不存在的工具。官方文档搜索用 `aliyun_doc_search`（ROS 传 category_id=28850）。仍无法确认时，在交付说明中标注未核实，不引入猜测的参数值、产品范围或部署结论，也不得据此放弃必填项核对。
3. 依赖联网的文档搜索（如 `aliyun_doc_search`）出现 DNS 解析失败等错误时属环境问题：不要反复重试同一搜索，改用本页离线官方知识与实际可用的元数据接口（如 `aliyun_api_doc`）。
4. API 元数据接口（如 GetResourceType）提示临时不可用时，按错误提示短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并把相关字段标注为未核实，不得据此认定接口或资源不受支持。

## 资源用途与依赖关系

| 类型 | 用途 | 必填属性 |
| --- | --- | --- |
| `ALIYUN::APIG::Service` | 在已有云原生API网关实例下创建服务 | `GatewayId` |
| `DATASOURCE::APIG::Service` | 按 `ServiceId` 查询一个已有服务的详情，只读，不创建资源 | `ServiceId` |
| `ALIYUN::APIG::Plugin` | 在已有云原生API网关实例下引用已有插件类创建插件 | `GatewayId`、`PluginClassId` |

- 同模板依赖链：网关 ID（参数）→ `ALIYUN::APIG::Service` → `DATASOURCE::APIG::Service` → `Outputs`。
- 数据源的 `ServiceId` 用 `Fn::GetAtt` 引用同模板服务资源的 `ServiceId` 时，引用表达式本身建立隐式依赖（ROS 先创建服务、后执行查询）；需要显式声明顺序时可在数据源上加 `DependsOn` 指向服务资源。
- 查询模板外已有服务时，数据源的 `ServiceId` 也可用 `Ref` 引用字符串参数，由调用方提供服务 ID。
- 插件依赖链：网关 ID 与插件类 ID（由参数或同模板已有资源提供）→ `ALIYUN::APIG::Plugin` → `Outputs`（常取 `PluginId`）。插件资源不创建网关实例或插件类，二者须已存在；插件类自身的创建/查询资源类型未在本材料中核实，需要时查官方文档。

## ALIYUN::APIG::Service 属性约束

以下均为该资源 `Properties` 下的顶层属性：

| 属性 | 类型 | 必填性 | 说明与约束 |
| --- | --- | --- | --- |
| `GatewayId` | string | 必填 | 已有云原生API网关的 ID，可用 `Ref` 引用已声明参数 |
| `SourceType` | string | 可选 | 服务来源类型，AllowedValues：`DNS`、`K8S`、`MSE_NACOS`、`FC3`、`SAE_K8S_SERVICE`、`VIP`、`AI`、`AGENT`；多条条件必填规则依赖该取值 |
| `ServiceName` | string | 条件必填 | 服务名称；`SourceType` 为 `VIP`/`DNS`/`AI` 时必须手动填写 |
| `GroupName` | string | 条件必填 | 服务分组名称；`SourceType` 为 `MSE_NACOS` 时必填 |
| `Namespace` | string | 可选 | `SourceType=K8S` 时表示 K8S 服务的命名空间；`MSE_NACOS` 下的语义离线摘要截断，使用前查官方 schema |
| `Addresses` | list | 可选 | 服务地址列表，长度约束 Min 0、Max 10；列表项内部结构未覆盖，使用前查官方 schema |
| `AiServiceConfig` | map | 可选 | AI 服务配置，仅 `SourceType=AI` 时适用；内部字段未覆盖，使用前查官方 schema |
| `Qualifier` | string | 可选 | 函数版本或别名；适用的来源类型离线摘要未注明，需要时查官方文档 |
| `ResourceGroupId` | string | 可选 | 资源组 ID |

## DATASOURCE::APIG::Service 属性约束

以下均为该数据源 `Properties` 下的顶层属性：

| 属性 | 类型 | 必填性 | 说明与约束 |
| --- | --- | --- | --- |
| `ServiceId` | string | 必填 | 待查询服务的 ID；引用写法见上文依赖关系 |
| `RefreshOptions` | string | 可选 | 栈更新时数据源的刷新策略，AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源；`Always` 的完整语义与默认值以官方文档为准 |

## ALIYUN::APIG::Plugin 属性约束

在已有云原生API网关实例下引用已有插件类创建插件。以下均为该资源 `Properties` 下的顶层属性（本页离线官方材料核实的输入范围）：

| 属性 | 类型 | 必填性 | 说明与约束 |
| --- | --- | --- | --- |
| `GatewayId` | string | 必填 | 已有云原生API网关实例的 ID，可用 `Ref` 引用已声明的 String 参数，由调用方提供 |
| `PluginClassId` | string | 必填 | 插件类（plugin class）的 ID，可用 `Ref` 引用已声明的 String 参数；插件类需已存在 |

- 输出属性（`Fn::GetAtt`）：`GatewayId`、`GatewayName`、`PluginClassId`、`PluginId`。`PluginId` 为创建出的插件 ID，常用作 `Outputs` 的取值；`GatewayName`、`PluginId` 仅为输出属性，不要写入 `Properties`；`GatewayId`、`PluginClassId` 既是必填输入属性，也出现在输出属性清单中。
- 其他输入属性与其他部署模式的条件必选项未在离线材料中核实；任务必需时查官方 schema（GetResourceType 的 ResourceType 传 `ALIYUN::APIG::Plugin`）或文末官方资源文档，无法确认时在交付说明中标注未核实，不得凭字段名或 API/SDK 参数推断 ROS 属性。
- 官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin

## Fn::GetAtt 输出属性与易错差异

- `ALIYUN::APIG::Service`：`Addresses`、`AiServiceConfig`、`GatewayId`、`GroupName`、`Namespace`、`Qualifier`、`ResourceGroupId`、`ServiceId`、`ServiceName`。
- `DATASOURCE::APIG::Service`：上述全部属性另加 `SourceType`。
- `ALIYUN::APIG::Plugin`：`GatewayId`、`GatewayName`、`PluginClassId`、`PluginId`（详见上文 Plugin 章节）。

易错差异：

- `SourceType` 仅是数据源的输出属性；对 `ALIYUN::APIG::Service` 资源执行 `Fn::GetAtt` 取 `SourceType` 不合法。`Fn::GetAtt` 只能使用对应类型上文列出的输出属性。
- `ServiceId`：资源侧仅为输出属性，不要写入其 `Properties`；数据源侧为必填输入属性。
- `ServiceName`、`GroupName` 在官方摘要中标注可选，但存在上表的条件必填规则，不要因“可选”而漏填。
- `RefreshOptions` 仅数据源支持。
- `ALIYUN::APIG::Plugin` 的 `GatewayId`、`PluginClassId` 既是必填输入属性也是合法输出属性；`PluginId`、`GatewayName` 仅为输出属性，写入其 `Properties` 不合法。

## 典型场景：先创建服务，再按依赖顺序查询

在同一 ROS 模板中先声明服务资源；数据源的 `ServiceId` 用 `Fn::GetAtt` 引用服务资源的 `ServiceId`，按隐式依赖在服务创建完成后执行查询；最后在 `Outputs` 中用 `Fn::GetAtt` 引用数据源的返回字段。

最短结构示例（尖括号占位符仅示意结构，必须替换为用户指定的逻辑 ID、参数名、输出名与实际取值；创建服务时还需按 `SourceType` 补齐条件必填属性，示例不能直接部署）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<网关ID参数名>": { "Type": "String" }
  },
  "Resources": {
    "<服务资源逻辑ID>": {
      "Type": "ALIYUN::APIG::Service",
      "Properties": { "GatewayId": { "Ref": "<网关ID参数名>" } }
    },
    "<服务查询逻辑ID>": {
      "Type": "DATASOURCE::APIG::Service",
      "Properties": { "ServiceId": { "Fn::GetAtt": ["<服务资源逻辑ID>", "ServiceId"] } }
    }
  },
  "Outputs": {
    "<输出名>": { "Value": { "Fn::GetAtt": ["<服务查询逻辑ID>", "GatewayId"] } }
  }
}
```

## ALIYUN::APIG::Plugin 完整示例（参数引用与输出）

适用条件：已存在云原生API网关实例与插件类，二者 ID 由调用方通过 String 参数提供，模板不创建网关实例或插件类。本例逐字使用逻辑 ID `Primary`、参数名 `PrimaryGatewayId`/`PrimaryPluginClassId`、输出名 `PrimaryResult`；这些名称仅逐字用于本示例，用户指定不同名称时按下文通用规则逐字保留用户命名，不得沿用示例名称。

完整 ROS JSON 模板（仅声明指定的资源、属性与输出；两个参数均为 String、无默认值，全部由调用方提供）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryGatewayId": { "Type": "String" },
    "PrimaryPluginClassId": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::APIG::Plugin",
      "Properties": {
        "GatewayId": { "Ref": "PrimaryGatewayId" },
        "PluginClassId": { "Ref": "PrimaryPluginClassId" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "PluginId"] }
    }
  }
}
```

输入与输出说明：

- `PrimaryGatewayId`（String）：已有网关实例 ID，经 `{"Ref": "PrimaryGatewayId"}` 写入资源 `Properties` 的 `GatewayId`。
- `PrimaryPluginClassId`（String）：已有插件类 ID，经 `{"Ref": "PrimaryPluginClassId"}` 写入资源 `Properties` 的 `PluginClassId`。
- 输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "PluginId"]}` 获取插件创建后的 `PluginId`，引用表达式建立对资源 `Primary` 的隐式依赖。
- 本例只声明用户要求的资源、属性与输出，不补齐可选默认值，也不添加条件或其他资源；仅支撑模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

### 最小条件控制与输出引用

仅在用户明确要求按条件决定是否创建插件时使用；用户未要求时不要主动添加条件或开关参数，上方完整示例即对应无条件创建单个插件的场景。最小结构如下（尖括号占位符须替换为用户指定名称，仅为结构片段、非完整模板）：在模板顶层与 `Resources` 同级声明 `"Conditions": { "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<候选值>"] } }`；在插件资源对象上添加与 `Type`、`Properties` 同级的 `"Condition": "<条件名>"`，`Properties` 仍按上文必填项填写；引用该资源属性的输出条目声明相同的 `"Condition": "<条件名>"`，`Value` 形如 `{"Fn::GetAtt": ["<插件资源逻辑ID>", "PluginId"]}`。

对应最小结构片段（尖括号占位符须替换为用户指定名称；开关参数与网关 ID、插件类 ID 参数须在 `Parameters` 中另行声明，本片段不是完整模板，也不构成命名建议）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<候选值>"] }
  },
  "Resources": {
    "<插件资源逻辑ID>": {
      "Type": "ALIYUN::APIG::Plugin",
      "Condition": "<条件名>",
      "Properties": {
        "GatewayId": { "Ref": "<网关ID参数名>" },
        "PluginClassId": { "Ref": "<插件类ID参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<插件资源逻辑ID>", "PluginId"] }
    }
  }
}
```

- `<开关参数名>` 为已声明的 String 参数，由调用方提供（可按用户要求配 AllowedValues）；`Fn::Equals` 的函数选择、操作数顺序与比较值以用户题面为准，逐项核对。
- 条件不成立时资源不创建、同条件输出不求值，避免对未创建资源执行 `Fn::GetAtt`（与下文通用规则一致）。
- 本片段仅示意条件控制与输出引用结构，不规定固定命名，也不构成必须遵循的资源组合；候选取值组合只是场景示意，不是 APIG 的产品限制。

## 命名与引用通用规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；本页占位示例不构成命名建议或固定引用写法，用户指定的引用表达式与目标优先于示例写法，即使示例使用另一种有效写法，也按用户约束输出。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性（见上文各类型清单），第一个元素必须是已声明资源的逻辑 ID；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得混用或合并为同一组规则。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值，也不主动添加用户未要求的资源或输出；典型场景仅为结构示意，其资源组合不是必须遵循的固定模式；可选能力（如 `Addresses`、`AiServiceConfig`、`RefreshOptions`、`ResourceGroupId`）仅在用户要求或满足启用条件时写入。
- 参数元数据 `AssociationProperty` 的取值必须已核实：先查 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md) 的高频参考表，表外取值按该页指引查官方文档。离线材料未覆盖 APIG 参数（如网关 ID）的 `AssociationProperty`，不得凭资源类型名拼造取值；即使模板规范要求为所有参数添加该字段，无法核实时也只省略该字段并在交付说明中注明未核实，`Label`、`Description` 等其余参数规范照常执行，不引入猜测值。
- 参数元数据 `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内部（与该参数的 `Type`、`AllowedValues` 同级），不是模板顶层字段，也不写入资源 `Properties`；只按用户明确指定的字段和值填写，未指定的元数据不主动补齐；交付复核时逐个参数核对用户明确指定的元数据。
- 用户要求参数必填时，不为该参数设置 `Default`，取值必须由调用方在调用时提供；参数定义内离线材料未核实合法性的字段（如 `Required`）不主动添加，用户明确指定时也只按指定字段和值写入该参数定义内部，并先按官方 ROS 模板规范核实，无法确认时在交付说明中如实标注。
- 用户明确指定输出条目的元数据（如 `Label`）时，写入 `Outputs` 下对应输出定义内部（与 `Value`、`Condition` 同级），字段与值同用户指定逐字一致，未指定的元数据不主动补齐；该字段合法性未经离线材料核实时，按上一条同样先核实官方 ROS 模板规范，不得凭其他模板或运行结果推断其有效性。
- 用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入；用户未授权改动的既有内容必须保留。
- 嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 资源附带 `Condition` 时，引用该资源属性的 `Outputs` 应使用相同条件，避免条件不成立、资源未创建时仍引用其属性。
- 用户要求按候选取值逐一声明 `Conditions`（如每个候选值一个 `Fn::Equals` 条件）时，即使某条件未被任何资源或输出引用，也逐项声明并核对函数与操作数顺序，不得因未引用而省略；条件名与用户给定逐字一致。用 `Fn::Equals` 比较参数取值时，常见写法为第一操作数 `{"Ref": "<已声明参数名>"}`、第二操作数为给定字面值；用户指定函数与操作数顺序时按其指定逐项核对。选择参数的 `AllowedValues` 取值与顺序也逐字保留。

## 必要校验

- 模板可解析为合法 JSON；资源类型名逐字为 `ALIYUN::APIG::Service`、`DATASOURCE::APIG::Service`。
- 涉及 `ALIYUN::APIG::Plugin` 时：资源类型名逐字为 `ALIYUN::APIG::Plugin`；必填项 `GatewayId`、`PluginClassId` 齐全且为 string；对其执行 `Fn::GetAtt` 的属性名在 `GatewayId`、`GatewayName`、`PluginClassId`、`PluginId` 之内。
- 必填项齐全（资源 `GatewayId`；数据源 `ServiceId`）；枚举值在 AllowedValues 内；条件必填项按 `SourceType` 补齐；`Addresses` 列表长度不超过 10。
- `Ref` / `Fn::GetAtt` 目标均已声明，`Fn::GetAtt` 属性名在对应类型的输出属性清单内；用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留。
- 用户明确指定的参数元数据（如 `AssociationProperty`、`AssociationPropertyMetadata`、`Label`）逐参数核对：位于 `Parameters` 下对应参数定义内，字段与值同用户指定一致，未擅自添加未指定的元数据；无法核实的 `AssociationProperty` 取值仍按上文通用规则省略并注明。
- 用户明确指定的输出或其他位置元数据逐项核对：位于对应定义内部、字段与值同用户指定一致，未擅自添加未指定项；用户要求必填的参数均未设置 `Default`。
- 带 `Condition` 的资源与引用其属性的 `Outputs` 条件一致。
- 条件模板逐项核对：`Conditions` 已按用户要求为每个候选取值声明（含未被引用的条件），函数与操作数顺序一致；参数 `AllowedValues` 的取值与顺序逐字保留；资源与输出顶层 `Condition` 指向已在 `Conditions` 声明的条件名。
- 模板可通过 ROS 模板校验：离线结构校验，或官方 `ValidateTemplate`（提供 `aliyun_api` 的环境用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`；`TemplateURL` 支持当前工作目录内的本地文件路径，避免把大模板内容直接作为参数传递）；当前环境无云端 API 工具时，完成离线校验，云端校验交由宿主环境执行。

## 未覆盖字段与官方来源

本页未覆盖或描述截断的字段，使用前查询目标官方 schema（ROS GetResourceType 或下列官方资源文档），无法确认时在交付中明确说明：

- `Addresses` 列表项内部结构；`AiServiceConfig` 内部字段。
- `Namespace` 在 `MSE_NACOS` 下的完整语义；`Qualifier` 适用的来源类型。
- `RefreshOptions` 的 `Always` 完整语义与默认值。
- `ALIYUN::APIG::Plugin` 除 `GatewayId`、`PluginClassId` 外的其他输入属性，以及其他部署模式的条件必选项（离线摘要仅覆盖上述两项输入与四个输出属性）；插件类（plugin class）自身的创建/查询资源类型。

官方来源：

- `ALIYUN::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service
- `DATASOURCE::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service
- `ALIYUN::APIG::Plugin`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin
