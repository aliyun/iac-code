# 多端低代码开发平台魔笔（MOBI）ROS 参考

本页适用于生成、修改与离线校验涉及魔笔（MOBI）资源的阿里云 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: 2015-09-01`），覆盖资源 `ALIYUN::MOBI::App`（创建应用）与数据源 `DATASOURCE::MOBI::Workspaces`（查询已有工作空间）的属性、返回值及相互依赖关系。其他 MOBI 资源类型不在本页范围内，使用前须查询官方 schema 确认，不得臆造参数、取值或产品范围。页面读取路径：`knowledge://clouds/aliyun/products/mobi/mobi.md`。字段依据离线官方 GetResourceType 摘要与文末官方来源核对；本页仅支撑模板生成与离线校验，不代表云端库存、权限、部署或运行时健康已验证。示例均为占位符最短局部片段，非完整模板；实际模板的逻辑 ID、参数名、输出名必须按用户指定逐字填写。

导航：查询顺序与离线边界 / 资源关系与依赖 / ALIYUN::MOBI::App / DATASOURCE::MOBI::Workspaces / 典型场景 / 通用约束 / 易错差异 / 必要校验 / 官方来源。

## 查询顺序与离线边界

1. 先读本页与 harness 内离线官方产品知识，确认资源类型名、必填字段、枚举与返回值。
2. 通用 ROS 模板语法、常用函数与条件部署见 `knowledge://clouds/aliyun/products/ros/ros-template.md`；参数元数据规范见 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。
3. 本页未覆盖的字段、嵌套结构或疑似版本差异，查询目标官方 schema：`GetResourceType`（ROS 传 `product=ros`、`action=GetResourceType`，以 `params.ResourceType` 指定目标资源类型）；不得凭字段名或 API/SDK 参数推断 ROS 层级与属性。
4. 离线环境边界：文档搜索可能因域名解析失败（如 `Temporary failure in name resolution`）报错，schema/元数据工具可能提示暂时不可用。此类属临时故障或环境边界，短暂等待后对同一调用重试一次；仍失败则如实报告并回退本页已核实的离线知识，不得反复重试网络搜索、不得据此认定 API 不受支持、不得臆造取值。仍无法确认的字段在交付说明中标注待官方 schema 确认。

## 资源关系与依赖

- `DATASOURCE::MOBI::Workspaces` 是数据源资源，只查询已有工作空间，不创建云资源；返回属性为 `WorkspaceIds` 与 `Workspaces`。
- `ALIYUN::MOBI::App` 创建魔笔应用，必须归属于一个工作空间，由必填属性 `AppWorkspaceId` 指定，须为单个工作空间 ID 字符串。
- `AppWorkspaceId` 有两种合法来源：
  1. 调用方直接提供：声明 String 参数并在 `AppWorkspaceId` 中 `Ref` 该参数，无需数据源；
  2. 模板内查询：声明 `DATASOURCE::MOBI::Workspaces`，用 `Fn::GetAtt` 取其 `WorkspaceIds`，再选取单个工作空间 ID 作为 `AppWorkspaceId`；若返回列表须用 `Fn::Select` 选取一项，返回结构须先经官方 schema 确认（见下文返回值说明）。
- 典型依赖链：先查询工作空间 → 选取单个工作空间 ID 填入 `AppWorkspaceId` → 创建应用 → 用 Outputs 输出应用标识（如 `AppId`）。属性中通过 `Ref` / `Fn::GetAtt` 引用另一资源返回值时，ROS 自动建立隐式依赖，数据源先于应用执行；仅当隐式依赖无法表达顺序时才用 `DependsOn`（见 ros-template 页）。
- 用户明确指定引用方式或引用目标时，逐项按其要求输出，不得用本页示例写法替代。

## ALIYUN::MOBI::App（创建应用）

### 属性（Properties）

均位于 `Resources.<逻辑ID>.Properties` 下：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `AppIcon` | string | 必填 | 应用图标，以标签（label）形式给出；系统默认提供图标，官方默认标签值为 `-1`。服务侧默认不改变 ROS 必填性质，仍须显式提供；用户指定取值时逐字采用，未指定时可使用官方默认标签 `"-1"`（该属性必填，非可选默认值） |
| `AppName` | string | 必填 | 应用名称 |
| `AppWorkspaceId` | string | 必填 | 应用所属工作空间的 ID，须为单个 ID 字符串；可取自调用方参数或数据源返回值选取 |
| `Template` | map | 必填 | 应用模板内容，为 JSON 对象（map）而非字符串；在 ROS JSON 模板中常通过 `Json` 类型参数经 `Ref` 传入，不要按 String 传值。内部子字段未包含在离线官方摘要中，使用前须查询官方 schema 确认结构，不得臆造子字段 |
| `AppDescription` | string | 可选 | 应用描述；可选能力，仅在用户要求时写入 |
| `AppType` | string | 可选 | 应用类型，`AllowedValues: ["Web", "Copilot"]`；`Web`：Web 应用，`Copilot`：Copilot 应用。不得使用枚举外取值，仅在用户要求时写入 |

### 返回值（Fn::GetAtt 可用属性）

`AppDescription`、`AppIcon`、`AppId`、`AppName`、`AppType`、`AppWorkspaceId`、`CreateTime`、`ModifiedTime`。

- `AppId` 为应用标识，常用于 Outputs 输出。
- `Fn::GetAtt` 的属性名必须来自上述列表，不得臆造属性。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mobi-app

## DATASOURCE::MOBI::Workspaces（查询已有工作空间）

### 属性（Properties）

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `RefreshOptions` | string | 可选 | 栈更新时数据源资源的刷新策略，`AllowedValues: ["Always", "Never"]`；`Never` 表示栈更新时从不刷新该数据源资源。可选能力，仅在用户要求或条件必填时写入；离线摘要描述被截断，完整语义以官方文档为准 |

该数据源无必填属性，可仅声明 `Type` 使用，不写可选属性时 `Properties` 可为空对象 `{}`。如需按名称等条件过滤工作空间或使用其他查询字段，先查询目标官方 schema 确认，不得凭字段名或 API/SDK 参数臆造。

### 返回值（Fn::GetAtt 可用属性）

`WorkspaceIds`、`Workspaces`。

- `WorkspaceIds`：工作空间 ID 查询结果，常用于获取 `AppWorkspaceId` 所需的工作空间 ID。离线官方摘要未给出其返回值类型与内部结构；若返回列表，须先用 `Fn::Select` 选取单个元素再传入 `AppWorkspaceId`，不得把整个列表直接作为字符串属性值。取单个 ID 或嵌套字段前，先查询官方 schema 确认结构再写引用。
- `Workspaces`：工作空间查询结果明细。其列表项的嵌套字段结构未包含在离线官方摘要中；需要具体项内字段时，查询官方 schema（GetResourceType）或官方文档页确认，不得从 API/SDK 参数推断 ROS 层级。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-mobi-workspaces

## 典型场景：先查询工作空间再创建应用

先声明 `DATASOURCE::MOBI::Workspaces` 查询已有工作空间，再据此创建 `ALIYUN::MOBI::App`，其 `AppWorkspaceId` 引用查询结果中的工作空间 ID，最后在 Outputs 用 `Fn::GetAtt` 输出 `AppId`。最短局部示例（占位符须替换为用户指定的逻辑 ID 与参数名；四个必填属性均显式声明）：

```json
{
  "Resources": {
    "<工作空间数据源逻辑ID>": {
      "Type": "DATASOURCE::MOBI::Workspaces"
    },
    "<应用逻辑ID>": {
      "Type": "ALIYUN::MOBI::App",
      "Properties": {
        "AppIcon": { "Ref": "<图标参数名>" },
        "AppName": { "Ref": "<名称参数名>" },
        "AppWorkspaceId": {
          "Fn::Select": ["<索引>", { "Fn::GetAtt": ["<工作空间数据源逻辑ID>", "WorkspaceIds"] }]
        },
        "Template": { "Ref": "<Json模板参数名>" }
      }
    }
  }
}
```

配套 Outputs 输出应用标识：

```json
{
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<应用逻辑ID>", "AppId"] }
    }
  }
}
```

- 逻辑 ID、参数名、输出名与取值一律以用户指定为准，逐字保留（见通用约束第 1 条）；示例占位符不是命名建议。
- `Fn::Select` 用法以 `WorkspaceIds` 返回列表为前提，其结构须先经官方 schema 确认；若返回单个 ID 则直接引用。索引从 0 开始（见 ros-template 页 `Fn::Select`），`<索引>` 仅为示意，实际按用户要求选取，或直接使用用户指定的工作空间 ID。
- `Template` 必填且为 map，经 `Json` 参数 + `Ref` 传入；其子字段未覆盖，占位符须替换为经官方 schema 确认的结构，不得臆造。
- 数据源无必填属性；`RefreshOptions` 为可选能力，仅在用户要求或条件必填时写入。
- 若工作空间 ID 由调用方直接提供，则去掉数据源，将 `AppWorkspaceId` 改为 `Ref` 对应 String 参数即可。
- 仅输出数据源查询结果时，可直接用 `{"Fn::GetAtt": ["<工作空间数据源逻辑ID>", "WorkspaceIds"]}` 作为 Outputs 的 Value，无需创建应用。

## 通用约束

1. 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
2. 引用规则（两个运算符合法目标不同，不得合并）：
   - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
   - `Fn::GetAtt`：只能获取已声明资源的合法属性（第一元素为资源逻辑 ID，第二元素为该资源支持的返回属性）；不能把参数或伪参数作为被取属性的资源。
3. 条件资源与输出：用 Conditions 配合 `Fn::Equals` 比较参数取值控制资源创建；资源带 Condition 时，引用该资源的输出必须带相同条件，否则条件为假时输出无法解析不存在的资源。
4. 属性填充边界：仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `AppDescription`、`AppType`、`RefreshOptions`）；可选能力可按用户需要介绍并说明启用条件，启用时满足其取值约束。用户以文字明确指定的取值（即使等于服务默认值）应显式写入对应 ROS 属性。
5. 层级与标识：常用嵌套字段须写明所属资源与完整属性路径（如 `ALIYUN::MOBI::App` 的 `Properties.Template` 为 map），区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级；资源类型、属性名、枚举值等技术标识保持原文，不得翻译。
6. 参数元数据：`Default`、`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写；用户要求参数全部由调用方提供时不设置 `Default`；模板内容等敏感参数可按用户要求设置 `"NoEcho": true`。通用参数规范见 template-parameters 页；如需设置关联类型，先在官方文档/知识库确认对应 AssociationProperty，不得臆造。
7. 修改边界：修改既有模板时保留用户指定命名与未授权改动的部分；本页资源约束仅适用于文中涉及的 MOBI 资源，不据此删除或改写模板中既有的非目标资源。
8. 任务级约束不推广：单个任务对 `AppType`、刷新策略、条件开关、环境选择等的选择属任务级约束，不得推广为 MOBI 产品的全局限制。
9. 未确认字段：任务必需但本页未覆盖或无法确认的字段（`Template` 子字段、`WorkspaceIds`/`Workspaces` 返回明细、过滤属性等）与版本差异，应查询目标官方 schema（GetResourceType / 官方文档）；无法在线访问时以离线官方知识为准并明确标注未确认项，不得臆造参数取值、产品范围或云端部署结果。

## 易错差异

- `Template` 是 map 类型：用 `Json` 参数 + `Ref` 传入；直接传 JSON 字符串会类型不匹配。
- `AppIcon` 必填：官方默认图标标签 `-1` 不改变其必填性质，仍须显式提供。
- 枚举越界：`AppType` 仅 `Web` / `Copilot`；`RefreshOptions` 仅 `Always` / `Never`。
- 属性跨资源误用：`Fn::GetAtt` 的属性名必须属于目标资源自身的返回属性列表（`App` 用 `AppId` 等；`Workspaces` 用 `WorkspaceIds` / `Workspaces`），不得把数据源输出属性与 App 属性混用。
- 列表当单值：`WorkspaceIds` 若返回列表，须经 `Fn::Select` 等选取后再赋给 `AppWorkspaceId`，不得把整个列表直接作为字符串。
- 条件输出漏条件：引用带 Condition 资源的输出未带相同条件时，条件为假将无法解析。

## 必要校验（离线）

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`，条件允许时通过 ROS 模板语法校验（如 ValidateTemplate）。
- 资源类型名、属性名、返回值属性名与官方 schema/文档一致；枚举取值在 `AllowedValues` 范围内。
- `ALIYUN::MOBI::App` 的必填属性 `AppIcon`、`AppName`、`AppWorkspaceId`、`Template` 均显式存在。
- 每个 `Ref` 目标已声明（资源/参数/伪参数）；每个 `Fn::GetAtt` 的资源已声明且属性在其返回属性列表内；Outputs 引用可解析。
- 引用条件资源的输出带相同 Condition。
- 用户指定的逻辑 ID、参数名、属性引用与元数据逐项核对一致。
- 离线校验通过不代表部署、库存、权限或运行时健康已验证。

## 官方来源

- `ALIYUN::MOBI::App`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mobi-app
- `DATASOURCE::MOBI::Workspaces`：https://help.aliyun.com/zh/ros/developer-reference/datasource-mobi-workspaces
- 字段、必填性与返回值以上述官方文档及离线提供的 ROS 资源目录 / GetResourceType 属性摘要为准；来源 URL 仅记录出处，不代表已实时联网核验；版本差异或未覆盖字段以 `GetResourceType` 查询结果为准。
