# 无影云手机（CloudPhone）镜像：ROS 资源与数据源

本页路径：`knowledge://clouds/aliyun/products/cloudphone/cloudphone.md`。

适用范围：在阿里云 ROS 原生模板（JSON/YAML，`ROSTemplateFormatVersion` 为 `2015-09-01`）中创建或查询无影云手机自定义镜像。覆盖 `ALIYUN::CloudPhone::Image` 资源与 `DATASOURCE::CloudPhone::Image` 数据源的属性、必填性、约束与返回属性，字段逐项对照文末官方来源核实；未覆盖字段与版本差异应在需要时查询目标官方 schema。本文知识用于模板生成与离线校验，不据此宣称库存、权限、部署或运行时健康已验证。

## 导航

- 资源关系与前置依赖：创建镜像的前置资源、数据源的查询能力边界。
- `ALIYUN::CloudPhone::Image`：从云手机实例创建自定义镜像（必填 `InstanceId`）。
- `DATASOURCE::CloudPhone::Image`：按 `ImageId` 只读查询单个已有镜像（必填 `ImageId`）。
- 易错差异：两类资源的输入/输出混淆点。
- 典型场景：先查询、再创建、后输出；仅查询变体（占位符最短局部示例）。
- 引用、命名与属性取舍：通用模板编写规则。
- 通用 ROS 模板规则（资源引用、条件部署、常用函数、`Outputs`、嵌套栈）：见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 校验与能力边界、查询顺序与临时失败处理、官方来源。

## 资源关系与前置依赖

- `ALIYUN::CloudPhone::Image` 的前置资源是已存在的云手机实例：`Properties.InstanceId`（必填）填实例 ID。来源实例为外部既有资源时，实例 ID 由调用方参数传入，写 `{"Ref": "<参数名>"}`；来源实例在同一模板内声明时，可直接 `Ref` 其逻辑 ID 或用 `Fn::GetAtt` 取其实例 ID 输出，形成隐式依赖。实例自身的资源类型与字段不在本页覆盖范围，需要时查询官方 ROS 资源目录确认，不得臆造类型名。
- `DATASOURCE::CloudPhone::Image` 是只读查询，不创建资源：`Properties.ImageId`（必填）是唯一查询条件，必须指向已存在的镜像，可来自参数或上游资源输出。它按单个 `ImageId` 查询，官方 schema 未提供按名称、状态等条件做列表筛选的参数；如需列表/过滤能力，应先查官方 ROS 数据源目录确认类型与字段，不得臆造过滤参数。
- 两者没有必然依赖：数据源查询已有镜像，`Image` 资源从实例创建新镜像；数据源的 `ImageId` 是查询输入，不是 `Image` 资源的创建来源，`Image` 资源也不接受“来源镜像”属性，其 `InstanceId` 不来自该数据源。
- 如需按环境/开关选择是否创建资源或输出，用 ROS `Condition`（如由 `Fn::Equals` 引用参数定义）门控资源与输出；`Condition` 只决定是否创建，不是镜像过滤条件，也不改变数据源按单个 `ImageId` 查询的事实。资源与输出的 `Condition` 须引用已声明的条件；引用被条件门控资源的输出应以同一条件门控，避免条件为假时引用未创建的资源。

## ALIYUN::CloudPhone::Image（创建自定义镜像）

以下均为该资源 `Properties` 顶层字段（扁平属性），本摘要未包含嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数推断额外 ROS 层级。

| 属性 | 类型 | 必填性 | 约束 |
|---|---|---|---|
| `InstanceId` | string | 必填 | 云手机实例 ID（镜像来源实例，前置依赖） |
| `ImageName` | string | 可选（按官方摘要） | 2~128 个字符；可包含字母、数字、冒号(:)、下划线(_)、连字符(-) |
| `Description` | string | 可选 | 2~256 个字符；不能以 `http://` 或 `https://` 开头 |

可用输出属性（`Fn::GetAtt` 合法目标）：`CreateTime`、`Description`、`ImageCategory`、`ImageId`、`ImageName`、`IsSelfShared`、`OsName`、`OsNameEn`、`OsType`、`Platform`、`Progress`、`Usage`。

- 输出新镜像标识使用 `ImageId`。其余输出属性的语义与取值摘要未给出，以官方文档为准，不得臆造。
- 必填性以官方 ROS schema 为准：本摘要标 `ImageName` 为可选；若目标环境 `GetResourceType` 返回不同必填性，或用户/任务明确要求命名，则必须显式提供 `ImageName` 并满足上述约束。不得凭 `CreateImage` 等 API/SDK 参数或记忆推断 ROS 属性必填性。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image

## DATASOURCE::CloudPhone::Image（查询单个镜像）

以下均为该数据源 `Properties` 顶层字段（扁平属性），无嵌套配置对象或列表项。

| 属性 | 类型 | 必填性 | 约束 |
|---|---|---|---|
| `ImageId` | string | 必填 | 要查询的镜像 ID（唯一查询条件），须已存在 |
| `RefreshOptions` | string | 可选 | 堆栈更新时数据源资源的刷新策略；AllowedValues：`Always`、`Never`；`Never` 表示堆栈更新时不刷新数据源资源（官方摘要原文），`Always` 为对应的刷新取值，精确语义以来源文档为准 |

可用输出属性（`Fn::GetAtt` 合法目标）：`CreateTime`、`Description`、`ImageCategory`、`ImageId`、`ImageName`、`IsSelfShared`、`OsName`、`OsNameEn`、`OsType`、`Platform`、`Progress`、`Status`、`Usage`。

`RefreshOptions` 仅在需要控制堆栈更新时的数据源刷新行为时启用；输出属性语义以官方文档为准。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image

## 易错差异

- 输入混淆：资源必填 `InstanceId`（创建来源实例），数据源必填 `ImageId`（查询目标镜像），不可互换；不要把 `ImageId` 填进 `Image` 资源的 `Properties`。
- `ImageId` 角色：对数据源既是必填输入，也是合法 `Fn::GetAtt` 输出属性（返回所查询镜像的 ID，见数据源输出列表）；对 `Image` 资源仅是 `Fn::GetAtt` 输出属性（返回新镜像 ID），不是其输入属性。
- `Status` 仅在数据源的输出列表中，`ALIYUN::CloudPhone::Image` 资源没有 `Status` 输出；`Fn::GetAtt` 前按目标类型的输出列表逐项核对，不要混用两份列表。
- `RefreshOptions` 仅属于数据源，不是 `Image` 资源的属性。
- `Description`、`ImageName` 的长度与字符约束只适用于 `Image` 资源的输入属性；数据源的同名项是输出属性，不存在输入约束。
- `Fn::GetAtt` 的属性名必须在该类型的可用输出列表中；即使与某个 `Properties` 字段同名，也以输出列表为准。
- 查询能力：该数据源按单个 `ImageId` 查询，不是按状态/名称等列出“可用镜像”的列表数据源；需要列表/过滤时另行确认官方 schema。

## 典型场景（先查询、再创建、后输出）

1. 调用方提供既有镜像 ID 参数，声明 `DATASOURCE::CloudPhone::Image` 读取其 `Status`、`OsType` 等属性，用于创建前核对或输出参考。
2. 声明 `ALIYUN::CloudPhone::Image`，`InstanceId` 指向既有云手机实例，创建新自定义镜像。
3. `Outputs` 用 `{"Fn::GetAtt": ["<镜像资源逻辑ID>", "ImageId"]}` 输出新镜像标识。

仅查询变体：只需读取既有镜像并输出其标识时，可仅声明 `DATASOURCE::CloudPhone::Image`，在 `Outputs` 用 `{"Fn::GetAtt": ["<数据源逻辑ID>", "ImageId"]}` 输出所查询镜像的 ID；用 `Condition` 门控该数据源时，引用它的输出以同一条件门控。

最短局部示例（尖括号为占位符，非完整模板；实际模板必须逐字使用用户指定的名称）：

数据源声明：

```json
{
  "<数据源逻辑ID>": {
    "Type": "DATASOURCE::CloudPhone::Image",
    "Properties": { "ImageId": { "Ref": "<镜像ID参数名>" } }
  }
}
```

镜像资源声明（仅含必填属性）：

```json
{
  "<镜像资源逻辑ID>": {
    "Type": "ALIYUN::CloudPhone::Image",
    "Properties": { "InstanceId": { "Ref": "<实例ID参数名>" } }
  }
}
```

输出新镜像 ID 与读取数据源属性：

```json
{ "Fn::GetAtt": ["<镜像资源逻辑ID>", "ImageId"] }
```

```json
{ "Fn::GetAtt": ["<数据源逻辑ID>", "Status"] }
```

## 引用、命名与属性取舍（通用规则）

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。此处只写通用规则，不固化任何场景的具体 ID。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源（含数据源资源）的合法返回属性；不得把参数或伪参数当作被取属性的资源。以上两条规则分别适用，不可合并为同一组合法目标。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `ImageName`、`Description`、`RefreshOptions`）仅在用户要求或启用条件满足时写入，并说明条件。
- 用户以文字明确指定的资源模式、版本或规格须落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 修改既有模板时，保留用户指定命名与未授权改动的部分；本页资源类型约束仅适用于上述 CloudPhone 镜像资源与数据源，不据此删改模板中其他既有资源。
- 任务必需但本页未确认的字段（如实例资源类型、列表/过滤数据源、输出属性的类型与默认值），应查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；仍无法确认时在交付说明中写明未确认项，不得臆造参数值或部署能力。

## 校验与能力边界

离线校验清单（模板生成后逐项执行）：

1. JSON 可解析，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 资源 `Type` 拼写正确，每个资源显式写出 `Properties`。
3. 必填属性齐全（资源 `InstanceId`；数据源 `ImageId`），长度、字符集、前缀与枚举约束满足。
4. 用户指定的逻辑 ID、参数名与引用表达式逐字核对；`Ref` 与 `Fn::GetAtt` 目标分别按上文规则合法；条件与输出引用逐项符合用户要求，`Condition` 引用已声明条件，引用被门控资源的输出以同一条件门控。
5. `Fn::GetAtt` 属性在对应类型的可用输出列表内。

可用时调用 ROS `ValidateTemplate` 做在线模板校验；校验服务临时不可用时，如实说明未能完成在线校验，不得宣称校验通过。模板校验通过仅证明语法、结构与字段合法，不代表镜像库存、账号权限、可部署性或运行时健康已验证。

## 查询顺序与临时失败处理

1. 先读本页与随任务提供的离线官方产品摘要，确认资源类型、必填字段与约束；通用 ROS 模板结构、资源引用、条件部署、常用函数与 `Outputs` 规则见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，产品字段仍以本页与官方 schema 为准。
2. 字段不确定时查 ROS `GetResourceType`（`ResourceType` 为目标类型）获取权威 schema；仍不足时用官方文档检索或本文来源 URL 页面。
3. 元数据或文档服务临时不可用（如“temporarily unavailable”提示、DNS 解析失败）时，短暂等待后对同一调用原样重试一次；仍失败则如实报告临时故障，不得把临时失败当作资源或 API 不受支持，也不得转而凭记忆断言必填性；改用已核实的离线官方知识并标注未确认项。不要反复重试同一失败调用或无目标地全库搜索。

## 官方来源

- `ALIYUN::CloudPhone::Image` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudphone-image
- `DATASOURCE::CloudPhone::Image` 属性与输出：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudphone-image