# 计算巢服务（ComputeNest）

本页地址：`knowledge://clouds/aliyun/products/computenest/computenest.md`。适用于阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中计算巢服务实例的创建与查询，覆盖 `ALIYUN::ComputeNest::ServiceInstance`（创建并部署服务实例）与 `DATASOURCE::ComputeNest::ServiceInstance`（查询已有服务实例）；其他 ComputeNest 资源类型不在本页范围。字段、必填性、枚举与输出依据文末官方来源的离线 GetResourceType 属性摘要核对。本页仅支撑模板编写与离线静态校验，不代表云端库存、权限、部署结果或运行时健康已验证。摘要未覆盖或截断的子字段、取值语义与版本差异，使用前必须查询目标资源类型的官方 schema（ROS/GetResourceType 或官方帮助页）确认，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 导航与查询顺序

- ROS 模板整体结构与最佳实践：`knowledge://clouds/aliyun/products/ros/ros-template.md`
- 参数定义与规则（Json 类型、NoEcho、AssociationProperty 等）：`knowledge://clouds/aliyun/products/ros/template-parameters.md`

1. 先读本页与随任务提供的离线官方摘要，确定资源类型、必填属性与可用输出。
2. 摘要未覆盖的字段（如 `Properties.Service` 内部子字段），在运行环境提供 API 调用工具（如 `aliyun_api`）时用其查询 ROS/GetResourceType（传入完整资源类型名）获取目标 schema；`aliyun_api_doc` 仅返回 API 文档，不是实时调用结果，不能替代该调用。无 API 调用工具时改用文档类工具与离线官方资料核对，未确认字段按第 5 条处理。
3. 仍不足时用 `aliyun_doc_search` 检索关键词（ROS 传 `category_id=28850`）；摘要仍不够时用 `web_fetch` 获取文末官方帮助页全文。
4. 工具返回 "temporarily unavailable" 或 DNS 解析失败等临时错误时：短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，改用已核实的离线官方知识，并注明未完成的在线校验；不得据此判定该 API 不受支持，不得虚构校验通过。
5. 网络不可用且离线资料仍未确认的字段，在交付中明确说明未核实，不得凭记忆填写必填属性名。

## 资源关系与选型

- 交付新的服务实例：声明 `ALIYUN::ComputeNest::ServiceInstance`，必填 `Properties.Service`（map）提供服务详情，是创建的前提。当调用方以 Json 参数整体提供服务配置时，用 `Ref` 将该参数赋给 `Service`；敏感输入可在参数上设置 `NoEcho: true`（可选能力，参数规则见导航页）。部署输入参数按需写入 `Properties.Parameters`（map）。
- 查询已有实例：声明 `DATASOURCE::ComputeNest::ServiceInstance`，必填 `Properties.ServiceInstanceId`（string），目标实例须已存在（外部创建或同栈先行创建）。数据源只读，不创建或修改实例，不能替代创建资源；查询结果（如 `Outputs`、`StatusDetail`）可供其他资源或模板 Outputs 引用。
- 同栈依赖：数据源的 `ServiceInstanceId` 可来自参数或外部输入，也可用 `Fn::GetAtt` 取同栈创建资源的 `ServiceInstanceId` 属性（在其可用输出列表内），形成“创建 → 查询”依赖，ROS 按引用顺序先创建后查询。`Ref` 对创建资源的返回值语义离线摘要未给出，使用前以官方 schema 核对，不得臆断。

## 创建资源：ALIYUN::ComputeNest::ServiceInstance

用途：创建并管理计算巢服务实例（部署服务商服务）。Properties 如下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.Service` | map | 必填 | 服务详情配置；可通过 `Ref` 引用 `Json` 类型参数整体传入。内部子字段摘要未展开，写入前用 ROS/GetResourceType 或官方文档核对子字段名称、层级与必填性，无法确认时明确说明。 |
| `Properties.Commodity` | map | 可选 | 云市场购买订单信息；服务未上架云市场时无需传入；其余免传条件摘要被截断，使用前核对官方文档。 |
| `Properties.ContactGroup` | string | 可选 | 报警联系人组。 |
| `Properties.DryRun` | boolean | 可选 | 是否对创建请求执行预检（PreCheck），含权限与实例状态校验；取值说明摘要被截断，启用前核对官方文档。 |
| `Properties.EnableInstanceOps` | boolean | 可选 | 实例是否具备代运维（O&M）功能；true 表示具备，完整取值语义见官方文档。 |
| `Properties.EnableUserPrometheus` | boolean | 可选 | 是否启用 Prometheus 监控；true=启用，false=不启用。 |
| `Properties.OperationName` | string | 可选 | 变更操作名称。 |
| `Properties.Parameters` | map | 可选 | 部署服务实例时输入的参数；内部键值结构摘要未展开，使用前按目标服务定义与官方 schema 核对。 |
| `Properties.PredefinedParameterName` | string | 可选 | 套餐名称。 |
| `Properties.ResourceAutoPay` | boolean | 可选 | 资源费用是否自动从余额扣款；true=自动支付，false=不自动支付。 |
| `Properties.ResourceGroupId` | string | 可选 | 资源组 ID。 |
| `Properties.ServiceInstanceName` | string | 可选 | 服务实例名称。 |
| `Properties.SpecificationCode` | string | 可选 | 商品规格 Code。 |
| `Properties.Tags` | list | 可选 | 服务实例标签；Length.Max=20（最多 20 项）；列表项内部结构以官方 schema 为准。 |
| `Properties.TemplateName` | string | 可选 | 模板名称。 |

## 查询资源：DATASOURCE::ComputeNest::ServiceInstance

用途：查询已有计算巢服务实例的属性；只读，不创建实例。Properties 如下：

| 属性路径 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.ServiceInstanceId` | string | 必填 | 待查询的服务实例 ID；可由参数传入，或用 `Fn::GetAtt` 引用同栈创建资源的 `ServiceInstanceId` 属性。 |
| `Properties.RefreshOptions` | string | 可选 | 栈更新时数据源刷新策略，AllowedValues：`Always`、`Never`；`Never` 表示栈更新时从不刷新该数据源。`Always` 的完整语义与默认值摘要未给出，使用前核对官方文档；用户未要求时不写。 |

## 输出属性与易错差异

`ALIYUN::ComputeNest::ServiceInstance` 可用输出属性（Fn::GetAtt）：`Components`、`CreateTime`、`EnableInstanceOps`、`EnableUserPrometheus`、`IsOperated`、`LicenseEndTime`、`MarketInstanceId`、`NetworkConfig`、`Output`、`Outputs`、`Parameters`、`PredefinedParameterName`、`Progress`、`ResourceGroupId`、`Service`、`ServiceInstanceId`、`ServiceInstanceName`、`ServiceType`、`Source`、`StatusDetail`、`SupplierUid`、`Tags`、`TemplateName`、`UpdateTime`、`UserId`。

`DATASOURCE::ComputeNest::ServiceInstance` 可用输出属性：`Components`、`CreateTime`、`EnableInstanceOps`、`EnableUserPrometheus`、`IsOperated`、`LicenseEndTime`、`MarketInstanceId`、`NetworkConfig`、`Outputs`、`Parameters`、`PredefinedParameterName`、`Progress`、`ResourceGroupId`、`Service`、`ServiceInstanceId`、`ServiceInstanceName`、`ServiceType`、`Source`、`StatusDetail`、`SupplierUid`、`Tags`、`TemplateName`、`UpdateTime`、`UserId`。

- `Output` 仅创建资源可用，数据源只有 `Outputs`；对数据源取 `Output` 属非法属性。`Output` 与 `Outputs` 的语义区别资料未给出，不作臆断；引用前按目标资源实际输出列表逐一核对属性名。
- `Fn::GetAtt` 第二元素必须取自对应资源类型的上述列表，列表外属性不得臆造；`Outputs` 等属性的内部结构摘要未展开，引用其子键前查询官方 schema 确认。
- 必填服务配置属性是 `Service`（map），不是 `ServiceId`；官方属性列表没有顶层 `ServiceId` 或 `ServiceVersion`。以 Json 参数整体传入服务配置时写 `"Service": { "Ref": "<参数名>" }`，不得把引用写到 `ServiceId` 下。
- 不得凭字段名或 OpenAPI/SDK 参数名推断 ROS 属性层级；API 参数与 ROS Properties 不一一对应。嵌套字段须写明所属资源与完整属性路径，区分 Properties、配置对象与列表项。
- 创建与查询两类资源的属性和输出不可混用；数据源 `ServiceInstanceId` 缺失或指向不存在的实例时无法得到查询结果。

## 条件化模板场景

按模式参数条件化创建或查询服务实例、或按开关跳过部署时的通用写法：

- 模式参数用 `String` 类型，`AllowedValues` 按需求列出全部合法值；调用方提供的参数不预设 `Default` 或具体取值。
- `Conditions` 中每个条件用 `Fn::Equals`：第一操作数 `Ref` 模式参数，第二操作数为对应模式字面值。
- 资源与输出通过各自的 `Condition` 键关联条件名；`Condition` 与 `Type`、`Properties` 同级，不写在 `Properties` 内。条件为假时资源不创建、输出不生效。
- 条件化数据源仍须显式写出 `Properties` 与必填 `ServiceInstanceId`；输出值用 `Fn::GetAtt` 取数据源合法属性。

最短局部示例（占位符，非完整模板）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [ { "Ref": "<模式参数名>" }, "<模式值>" ] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "DATASOURCE::ComputeNest::ServiceInstance",
      "Condition": "<条件名>",
      "Properties": { "ServiceInstanceId": { "Ref": "<实例ID参数名>" } }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": [ "<资源逻辑ID>", "UserId" ] }
    }
  }
}
```

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的占位符不代表可用命名。
- `Ref` 的合法目标：已声明资源、已声明参数、支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅已声明资源（含数据源资源）的合法输出属性；第一元素必须是资源逻辑 ID，第二元素必须在该资源类型的可用输出属性列表内；不能把参数或伪参数作为被取属性的对象。
- 两条规则的合法目标集合不同，不得合并：参数与伪参数可作 `Ref` 目标，但不可作 `Fn::GetAtt` 目标。
- 最短局部示例（占位符，非固定答案）：

```json
{"Ref": "<已声明参数或资源逻辑ID>"}
```

```json
{"Fn::GetAtt": ["<已声明资源逻辑ID>", "UserId"]}
```

## 属性补全纪律

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性；不主动补齐可选默认值（如未要求时不写 `RefreshOptions`、`DryRun`、`Tags`、`EnableInstanceOps` 等）。
- 可以介绍常用可选能力，但须说明启用条件（如 `Commodity` 仅云市场购买场景需要），由用户决定是否写入。
- 用户以文字明确指定的模式、版本或规格，必须落实到对应 ROS 属性并显式写入，即使与默认值相同。
- 任务必需但本页未确认的字段（如 `Service` 子字段），先查目标官方 schema（ROS/GetResourceType）或官方文档；无法确认时在交付说明中写明，不得虚构，不预设未核实的参数值或云端部署结果。

## 校验与适用边界

- 交付前确认模板为可解析 JSON/YAML，结构键完整（`ROSTemplateFormatVersion`，按需的 `Parameters`/`Conditions`/`Resources`/`Outputs`），每个资源显式写出 `Properties`。
- 静态检查：资源类型与属性名对照官方 schema；必填属性齐全；条件必填项按场景核对；枚举与长度约束（如 `RefreshOptions`、`Tags`）合法；`Ref`/`Fn::GetAtt` 目标已声明且所取属性在该资源输出列表中。
- 在线校验（如 ROS/ValidateTemplate）仅在运行环境提供 API 调用工具（如 `aliyun_api`）时可用；只有文档类工具时完成上述离线静态检查，并注明未完成的在线校验。工具暂时不可用时按上文重试规则处理，仍失败则报告临时失败，不得虚构校验通过。
- 静态检查通过不代表已验证云端库存、权限、部署结果或运行时健康，不得作此类宣称。
- 未覆盖字段与版本差异：以文末官方链接与 ROS/GetResourceType 实时结果为准。

## 官方来源

- ALIYUN::ComputeNest::ServiceInstance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-computenest-serviceinstance
- DATASOURCE::ComputeNest::ServiceInstance：https://help.aliyun.com/zh/ros/developer-reference/datasource-computenest-serviceinstance
- 字段摘要来自随任务提供的离线官方资料（ROS 资源目录与 GetResourceType 属性摘要）。摘要中被截断的描述（`Service` 内部结构、`Commodity` 其余免传条件、`DryRun`/`EnableInstanceOps` 取值语义、`RefreshOptions` 的 `Always` 语义与默认值、`Tags` 列表项结构、`Outputs` 内部结构）使用时核对官方原文。
