# 应用实时监控服务 ARMS ROS 资源参考

本页（`knowledge://clouds/aliyun/products/arms/arms.md`）是应用实时监控服务 ARMS 的 ROS 知识文档，依据 ROS 官方资源文档离线摘要整理 `ALIYUN::ARMS::Rum`（创建 RUM 应用）与 `DATASOURCE::ARMS::XTraceApp`（按 PID 查询已有 XTrace 应用）的属性、返回值、依赖关系与条件约束，并给出通用模板编写规则与必要校验。

本页同时覆盖 `ALIYUN::ARMS::RetcodeApp`（创建前端/浏览器监控应用）：其属性约束、生效环境条件、返回属性与最小 ROS 示例见「ALIYUN::ARMS::RetcodeApp（创建前端监控应用）」，同样依据 ROS 官方资源文档离线摘要整理。

## 导航

- 资源汇总与依赖：见「资源总览」「资源关系」
- 属性、条件必填与返回值：见「ALIYUN::ARMS::Rum（创建 RUM 应用）」「DATASOURCE::ARMS::XTraceApp（查询已有 XTrace 应用）」
- 前端监控应用（RetcodeApp）属性、输出与最小示例：见「ALIYUN::ARMS::RetcodeApp（创建前端监控应用）」
- 引用运算符、命名保留与填写规则：见「引用与模板编写通用规则」
- 组合示例：见「典型场景示例」
- 字段查询与工具重试：见「查询顺序、工具选择与重试」
- 交付检查清单：见「必要校验」
- 相关专题：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（AssociationProperty、Label、分组）、[产品知识导航](knowledge://clouds/aliyun/products/index.md)

## 适用范围与验证边界

- 适用于生成与离线校验涉及上述两类资源的阿里云原生 ROS 模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）。
- 本页约束仅适用于上述两个资源类型，不推广为 ARMS 产品或其他产品的全局限制；不得据此删除或改写模板中既有的非目标资源。
- 本页仅覆盖已列出的字段；其他 ARMS 资源类型、未覆盖字段、嵌套项结构或版本差异，使用前应通过 ROS `GetResourceType` 查询官方 schema 或核对官方资源文档，无法确认时明确说明，不得凭字段名或 API/SDK 参数推断 ROS 层级与取值。
- 验证边界为模板生成与离线模板校验，不代表已验证云端库存、权限、部署或运行时健康。
- 上述适用与验证边界同样适用于本页新增的 `ALIYUN::ARMS::RetcodeApp`；前文「上述两类/两个资源类型」指 Rum 与 XTraceApp，RetcodeApp 小节的字段约束仅适用于该资源类型自身，不影响其他资源的既有规则。

## 资源总览

| 资源类型 | 用途 | 必填属性 | 可用返回属性 |
| --- | --- | --- | --- |
| `ALIYUN::ARMS::Rum` | 创建 RUM（真实用户监控）应用 | `AppName`、`SiteType` | `CdnDomain`、`Endpoint`、`Pid` |
| `DATASOURCE::ARMS::XTraceApp` | 按 `Pid` 查询已有 XTrace 应用 | `Pid` | `CreateTime`、`Pid`、`ResourceGroupId`、`Tags`、`XTraceAppName` |
| `ALIYUN::ARMS::RetcodeApp` | 创建前端监控（浏览器监控/Retcode）应用 | `RegionId`、`RetcodeAppName`、`RetcodeAppType` | `AppId`、`Pid` |

## 资源关系

- `ALIYUN::ARMS::Rum` 创建 RUM 应用，是栈管理的资源，创建后可通过 `Fn::GetAtt` 获取返回属性。
- `DATASOURCE::ARMS::XTraceApp` 只查询**已有**的 XTrace 应用，只读取信息，不创建、不管理应用；目标应用须在查询前已存在，必填输入 `Pid` 由调用方提供（字面值或 `Ref` 已声明参数）。
- 两者无必然依赖：官方文档未给出「RUM 应用返回的 `Pid` 可直接作为 `DATASOURCE::ARMS::XTraceApp` 查询输入」的关系，不得默认二者互通；仅当用户明确要求且确认目标应用类型匹配时，才把一个资源的输出用作另一资源的输入。
- `ALIYUN::ARMS::RetcodeApp` 创建前端监控（浏览器监控）应用，是栈管理的创建型资源，创建后可通过 `Fn::GetAtt` 获取 `AppId`、`Pid`；与 Rum、XTraceApp 无必然依赖，官方摘要未给出三者之间的依赖或输出（含 `Pid`）互通关系，不得默认把一方输出用作另一方输入。

## ALIYUN::ARMS::Rum（创建 RUM 应用）

可写属性均直接位于资源 `Properties` 下；除 `Tags` 为列表外均为字符串字段，无嵌套配置对象：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.AppName` | string | 必填 | RUM 应用名称，最长 64 字符；通过参数施加长度约束时不应超过该资源层上限。 |
| `Properties.SiteType` | string | 必填 | 应用类型，枚举（小写）：`web`、`miniapp`、`ios`、`android`。 |
| `Properties.PackageName` | string | 条件必填 | Android 应用包名；`SiteType` 为 `android` 时必填，其他类型不主动填写。 |
| `Properties.AppGroup` | string | 可选 | 应用所属分组。 |
| `Properties.Description` | string | 可选 | 应用描述。 |
| `Properties.Language` | string | 可选 | 应用的编程语言。 |
| `Properties.NickName` | string | 可选 | 应用昵称。 |
| `Properties.RealRegionId` | string | 可选 | 应用所在地域；可留空或设置为华东 2 金融云（China East 2 Finance）；摘要未给出具体取值字符串，使用前经官方 schema 确认，不得推断其他取值。 |
| `Properties.ResourceGroupId` | string | 可选 | 应用所属资源组 ID。 |
| `Properties.Source` | string | 可选 | 来源，保留参数，不主动填写。 |
| `Properties.Tags` | list | 可选 | 标签列表，每项为键值对，最多 20 项（`Length.Max = 20`）；列表项子字段名与完整属性路径摘要未给出，生成前查官方 schema 确认（工具选择见「查询顺序、工具选择与重试」），不得凭 API/SDK 参数名推断嵌套字段。 |

返回属性（`Fn::GetAtt` 合法目标）：`CdnDomain`、`Endpoint`、`Pid`；各返回字段的详细语义以官方资源文档为准。

## DATASOURCE::ARMS::XTraceApp（查询已有 XTrace 应用）

可写属性均直接位于资源 `Properties` 下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.Pid` | string | 必填 | 待查询已有 XTrace 应用的进程标识（PID），由调用方提供（字面值或参数引用），必须指向已有应用。 |
| `Properties.RefreshOptions` | string | 可选 | 栈更新时数据源资源的刷新策略，枚举：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源资源；`Always` 的完整语义与默认值摘要未给出，需要精确语义时核对官方文档；不主动补齐该可选属性。 |

返回属性（`Fn::GetAtt` 合法目标）：`CreateTime`、`Pid`、`ResourceGroupId`、`Tags`、`XTraceAppName`；返回 `Tags` 的结构未在摘要中展开，需要嵌套解析时查询官方 schema。

### 字段方向易错差异

- 数据源的可写属性只有 `Pid` 与 `RefreshOptions`；`CreateTime`、`XTraceAppName`、`Tags`、`ResourceGroupId` 是返回属性，只能读取，不能写入 `Properties`。
- `Pid` 既是数据源的必填入参，也是其返回属性，二者同名但层级不同：输入 `Properties.Pid` 是查询条件，`Fn::GetAtt` 取到的 `Pid` 是查询结果；在 Outputs 中应通过 `Fn::GetAtt` 获取返回属性。
- `Tags`、`ResourceGroupId` 在 Rum 中是可写输入，在 XTraceApp 中是只读输出，方向相反，勿混用。
- `PackageName` 的条件必填只针对 `SiteType` 为 `android`，不要对其他类型补齐。

## ALIYUN::ARMS::RetcodeApp（创建前端监控应用）

以 ROS 模板为前端应用创建浏览器监控（Retcode）任务，即前端监控应用，属于栈管理的创建型资源。可写属性均直接位于资源 `Properties` 下，均为字符串字段，无嵌套配置对象：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.RegionId` | string | 必填 | 地域 ID，官方 schema 允许值：`cn-hangzhou`、`ap-southeast-1`；摘要标注默认 `cn-hangzhou`，但该属性必填，应由调用方显式提供，模板中不代填默认值。目标地域不在上述枚举内时，先经官方 schema 确认支持情况，不得推断枚举外地域可用。 |
| `Properties.RetcodeAppName` | string | 必填 | 要创建浏览器监控的应用名称。摘要未给出长度或字符约束，需要施加参数级长度约束时先查官方 schema，不得自拟上限，也不得沿用其他资源（如 Rum 的 64 字符上限）推断。 |
| `Properties.RetcodeAppType` | string | 必填 | 应用类型，枚举（小写）：`web`、`weex`、`mini_dd`、`mini_alipay`、`mini_wx`、`mini_common`。摘要未展开各枚举语义，需按端类型精确选型时核对官方文档。 |

返回属性（`Fn::GetAtt` 合法目标）：`AppId`、`Pid`；各返回字段的详细语义以官方资源文档为准。二者只能读取，不能写入 `Properties`；`Pid` 在本资源中只是返回属性，与 Rum、XTraceApp 输出的互通限制见「资源关系」。

生效所需的环境条件与填写边界：

- 三个必填属性均由调用方显式提供（字面值或 `Ref` 已声明参数）；仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。
- `RegionId` 决定应用创建所在地域，`RegionId`、`RetcodeAppType` 的取值必须落在上述官方枚举内；用户未限定模板范围时，可在参数级用 `AllowedValues` 与官方枚举对齐（参数约束不改变产品字段约束），避免通过参数校验却不被资源接受的输入；用户限定仅使用指定资源、属性和输出时，按其约束交付，不额外添加元数据。
- `RegionId` 的允许值是 `ALIYUN::ARMS::RetcodeApp` 的字段级约束，不是 ARMS 产品的全局地域限制，不得因栈部署在其他地域而改写该列表。
- 模板生成与离线校验仅证明结构与引用正确；目标地域的 ARMS 服务可用性、账号开通与权限属于部署前提，本页未验证，不得据此宣称已可部署。
- 其他部署模式的条件必选项、未覆盖字段或版本差异，使用前通过 ROS `GetResourceType` 查询官方 schema 核对（工具选择见「查询顺序、工具选择与重试」），无法确认时明确说明。
- 本资源为独立创建型资源，与本页 Rum、XTraceApp 无必然依赖；无需为创建它而额外声明其他 ARMS 资源，也不得默认其输出可用作其他资源的输入。

### 最小 ROS 示例（以模板创建前端监控应用）

场景：创建一个前端监控应用，地域、应用名称与应用类型全部由调用方通过 String 参数提供，栈输出返回应用的 `Pid`。本例使用公开约定的固定命名：资源逻辑 ID `Primary`，参数 `PrimaryRegionId`、`PrimaryRetcodeAppName`、`PrimaryRetcodeAppType`，输出 `PrimaryResult`；这些名称仅在本例中逐字使用，实际业务模板以用户指定的命名逐字替换（见「引用与模板编写通用规则」）。仅使用指定资源、属性和输出，不添加条件、元数据或其他资源。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRegionId": { "Type": "String" },
    "PrimaryRetcodeAppName": { "Type": "String" },
    "PrimaryRetcodeAppType": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::ARMS::RetcodeApp",
      "Properties": {
        "RegionId": { "Ref": "PrimaryRegionId" },
        "RetcodeAppName": { "Ref": "PrimaryRetcodeAppName" },
        "RetcodeAppType": { "Ref": "PrimaryRetcodeAppType" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": { "Value": { "Fn::GetAtt": ["Primary", "Pid"] } }
  }
}
```

输入与适用性说明：

- 三个参数均为 `String`、无默认值，由调用方在部署时提供：`PrimaryRegionId` 经 `Ref` 传入 `RegionId`（取值须在 `cn-hangzhou`、`ap-southeast-1` 内），`PrimaryRetcodeAppName` 传入 `RetcodeAppName`，`PrimaryRetcodeAppType` 传入 `RetcodeAppType`（取值须在 `web`、`weex`、`mini_dd`、`mini_alipay`、`mini_wx`、`mini_common` 内）。
- 资源显式声明 `Properties`，恰好包含三个必填属性，不补齐可选默认值；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "Pid"]}` 获取已声明资源的合法返回属性，未添加未要求的资源、输出或元数据。
- 本例未使用条件创建；需要按环境条件创建时，按「引用与模板编写通用规则」的条件一致性规则，为资源与引用其属性的输出挂相同条件。
- 如实际部署，栈创建成功后可在栈输出中核对 `PrimaryResult` 返回该应用的非空 `Pid`，作为部署侧可验证检查点；`AppId` 为另一合法返回属性，本例未输出。

离线可验证检查点（仅证明模板生成与离线校验，不宣称云端库存、权限、部署或运行时健康）：

1. 模板可被 python3 `json` 模块解析，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. 唯一资源 `Type` 拼写为 `ALIYUN::ARMS::RetcodeApp`，显式 `Properties` 恰好包含 `RegionId`、`RetcodeAppName`、`RetcodeAppType` 三个必填属性。
3. 三个属性均通过 `Ref` 引用已在 `Parameters` 声明的 String 参数，无未声明引用；调用方取值满足上述官方枚举。
4. 输出 `PrimaryResult` 的表达式为 `{"Fn::GetAtt": ["Primary", "Pid"]}`，属性名在该资源返回属性列表（`AppId`、`Pid`）内。
5. 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留，未添加未要求的资源、输出或元数据。

## 引用与模板编写通用规则

- 命名保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代；用户明确指定的参数名、输出名同样逐字保留。本页占位符不是默认命名，本规则优先于本页任何示例。
- 引用目标（两个运算符分别核对，不得合并为同一组合法目标）：
  - `Ref`：可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数（如 `ALIYUN::Region`、`ALIYUN::StackId`）；引用资源时的具体返回值与可用伪参数列表以官方文档为准。
  - `Fn::GetAtt`：只能获取已声明资源的合法返回属性，形式为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；属性名必须在该资源类型的可用返回属性列表内（见上文两资源小节）；参数与伪参数不能作为被取属性的资源。
- 最小填写：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性及其默认值；常用可选能力在用户要求或场景需要时启用并满足其启用条件：`Tags` 用于绑定标签（最多 20 项）、`ResourceGroupId` 用于指定资源组、`PackageName` 仅在创建 Android 应用时必填、`RefreshOptions` 仅在需要控制栈更新时数据源刷新行为时设置。
- 显式取值：用户以文字明确指定的取值、资源模式、版本或规格必须落实到对应 ROS 属性，即使等于服务默认值也显式写入；这与「不主动补齐可选默认值」不冲突：前者是用户要求，后者是未经要求。用户指定的命名及未授权改动的部分必须保留。
- 参数约束对齐：参数级约束（`MinLength`/`MaxLength` 等）是模板输入约束，不改变产品字段约束；参数传入产品字段时，其约束应与官方限制对齐（如传入 `AppName` 的参数长度约束不应超过 64 字符），避免通过参数校验却超出产品限制的输入。
- 元数据与范围优先级：参数的 `AssociationProperty` 等元数据仅在核实官方支持取值后填写，未确认时省略，不得自拟取值；本规则优先于「所有参数都添加 AssociationProperty」等通用最佳实践，不得为满足最佳实践而猜测取值。输出的 `Label`、`Description` 等附加元数据同样不主动补齐：用户明确限定模板范围（如仅使用指定的资源、输出或字段）或要求保留指定结构时，只交付要求的内容，通用最佳实践与本页示例均让位于用户明确约束；用户未限定且元数据取值已核实时，方可按最佳实践补充。
- 上述命名保留、引用目标与最小填写规则同样适用于 `ALIYUN::ARMS::RetcodeApp`；其 `Fn::GetAtt` 合法返回属性为 `AppId`、`Pid`（见「ALIYUN::ARMS::RetcodeApp（创建前端监控应用）」小节；上文「两资源小节」原指 Rum 与 XTraceApp）。
- 条件一致性：需要按条件创建时，在 `Conditions` 中用 `Fn::Equals` 比较（如某个模式参数的 `Ref` 与其某个允许值），并在对应资源上挂 `Condition`；引用该资源属性的输出应使用相同条件，避免条件不成立时引用未创建的资源。

## 典型场景示例

场景：创建一个 RUM 应用，同时按调用方提供的 PID 查询已有 XTrace 应用，并在 Outputs 中引用两个资源的返回属性。示例以通过 JSON 解析与结构校验（实时校验工具可用时再加 ROS 模板校验）为离线可验证标准，不写入未经核实的参数取值，不宣称云端部署结果；实际生成时以用户指定的名称逐字替换占位符。该场景仅为组合示例，不表示 ARMS 仅支持这两类资源，也不表示两者之间存在依赖。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<XTracePidParam>": { "Type": "String" }
  },
  "Resources": {
    "<RumApp>": {
      "Type": "ALIYUN::ARMS::Rum",
      "Properties": {
        "AppName": "<rum-app-name>",
        "SiteType": "web"
      }
    },
    "<XTraceQuery>": {
      "Type": "DATASOURCE::ARMS::XTraceApp",
      "Properties": {
        "Pid": { "Ref": "<XTracePidParam>" }
      }
    }
  },
  "Outputs": {
    "<RumPidOut>": { "Value": { "Fn::GetAtt": ["<RumApp>", "Pid"] } },
    "<XTraceNameOut>": { "Value": { "Fn::GetAtt": ["<XTraceQuery>", "XTraceAppName"] } }
  }
}
```

要点：

- 每个资源显式声明 `Properties`；只写必填属性（Rum 的 `AppName`、`SiteType`，数据源的 `Pid`），不补齐可选默认值。
- 数据源 `Pid` 通过 `Ref` 引用已声明参数；Outputs 通过 `Fn::GetAtt` 获取已声明资源的合法返回属性。

## 查询顺序、工具选择与重试

1. 优先使用本页已核对的字段、枚举与约束（来自官方离线摘要）。
2. 工具选择（先确认当前环境实际可用的工具列表，再决定查询路径）：
   - `aliyun_doc_search`：官方文档搜索，ROS 主题传 `category_id=28850`，用于定位官方资源文档与字段说明。
   - `aliyun_api_doc`：查询 API 文档/契约（如 `GetResourceType`、`ValidateTemplate` 的出入参说明），用于了解 API 用法；不要假定它返回实时资源属性 schema。
   - 实时属性 schema 与模板校验需要 `aliyun_api` 等实际调用工具（如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`）；执行环境未必提供 `aliyun_api`/`ros_stack`，缺失时不要尝试调用或重试，直接改用离线官方知识与本地校验。
3. 本页未覆盖的字段、嵌套项结构、版本差异或需官方确认的取值：按上述工具选择查询目标官方 schema 或核对官方资源文档；来源 URL 仅用于溯源，不要尝试联网抓取；API/SDK 的参数字段不能用来推断 ROS 属性层级，一切以 ROS 资源 schema 为准；无法确认时明确标注「未经官方 schema 确认」，不得猜测取值或虚构属性。
4. 重试边界（区分两类失败）：工具不存在或环境不支持不是临时故障，不重试，按第 2 条改走离线路径；工具存在但返回「临时不可用」时，短暂等待后对同一调用重试一次，仍失败则如实报告临时失败并基于离线知识继续，不得把该 API 当作不支持或资源类型不存在，也不要反复重试。
5. 在线文档搜索因网络/DNS 解析失败时：不要反复重试，改用离线官方知识；无法确认的字段按第 3 条标注。

## 必要校验

1. 模板为合法 JSON/YAML，且包含 `ROSTemplateFormatVersion` 为 `"2015-09-01"`。
2. 资源 `Type` 拼写正确；必填属性齐全：Rum 的 `AppName`、`SiteType`，XTraceApp 的 `Pid`。
3. 枚举取值合法（`SiteType`、`RefreshOptions`）；长度约束与官方一致；条件必填满足（`android` 时含 `PackageName`）。
4. `Fn::GetAtt` 的逻辑 ID 指向已声明资源且属性名在其返回属性列表内；`Ref` 目标为已声明资源、参数或支持的伪参数。
5. 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留，逐项核对；用户限定范围时，确认未添加未要求的资源、输出或元数据，未改动未授权部分。
6. 带 `Condition` 的资源与引用其属性的输出挂相同条件。
7. 实时调用工具可用时使用 ROS 模板校验（`ValidateTemplate`）验证模板；不可用时以本地离线校验为交付的可验证标准：用 python3 `json` 模块解析模板（YAML 用等价解析器），按第 1–6 条逐项断言（格式版本、必填属性、枚举与约束、引用表达式、命名逐字保留）；本地校验通过仅证明结构与引用正确，不宣称云端校验、部署或运行时结果。
8. `ALIYUN::ARMS::RetcodeApp` 模板：必填属性 `RegionId`、`RetcodeAppName`、`RetcodeAppType` 齐全；字面取值须落在官方枚举（`RegionId`：`cn-hangzhou`、`ap-southeast-1`；`RetcodeAppType`：`web`、`weex`、`mini_dd`、`mini_alipay`、`mini_wx`、`mini_common`），经参数传入时按调用方提供值或参数 `AllowedValues` 核对；`Fn::GetAtt` 只取其返回属性 `AppId`、`Pid`。

## 官方来源

- `ALIYUN::ARMS::Rum`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-rum#concept-6366590
- `DATASOURCE::ARMS::XTraceApp`：https://help.aliyun.com/zh/ros/developer-reference/datasource-arms-xtraceapp
- `ALIYUN::ARMS::RetcodeApp`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-arms-retcodeapp#concept-2478123

本文依据所提供的 ROS 官方资源目录与 `GetResourceType` 属性离线摘要整理；URL 记录来源出处，不代表已实时联网核验。未覆盖字段、被截断的语义与版本差异以上述官方文档及实时 schema 为准。