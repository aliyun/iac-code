# 实时数仓 Hologres（Hologram）ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/hologram/hologram.md`。适用于生成与离线校验涉及实时数仓 Hologres 的阿里云 ROS 原生 JSON 模板，覆盖 `ALIYUN::Hologram::Instance`（创建实例）与 `DATASOURCE::Hologram::Instance`（查询实例）。字段、类型、枚举与约束以官方 ROS 文档及 GetResourceType 属性摘要的离线证据为准（来源见文末）；摘要中截断或未覆盖的内容标注“待核实”，使用前应查询目标官方 schema（ROS/GetResourceType 或官方文档）确认，不得凭字段名或 API/SDK 参数推断 ROS 层级。本页仅覆盖模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航

- 资源关系与依赖
- 命名与引用规则
- ALIYUN::Hologram::Instance：必填属性、可选属性与条件约束、输出属性
- DATASOURCE::Hologram::Instance：属性、输出与易错差异
- 典型场景：创建实例并用数据源查询（占位符局部示例）
- 通用模板规则
- 查询顺序与临时失败处理
- 校验、待核实项与官方来源

跨产品通用指引：ROS 原生模板实践（条件部署、Outputs 的 `Label` 约定、常用函数）见 `knowledge://clouds/aliyun/products/ros/ros-template.md`；模板参数规范（`AssociationProperty`、`Label`、分组）见 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。本页聚焦 Hologres 特有字段与约束。

## 资源关系与依赖

- `ALIYUN::Hologram::Instance`：创建 Hologres 实例，声明规格、存储、付费方式与网络端点等属性，是创建类主资源；输出属性 `InstanceId` 可供下游引用。
- `DATASOURCE::Hologram::Instance`：按 `InstanceId` 查询单个实例的详情，不创建或修改实例，是数据源资源；类型使用 `DATASOURCE::` 前缀。
- 两类资源均声明在模板 `Resources` 段。依赖方向：查询资源依赖一个已存在的实例 ID。
  - 查询同模板创建的实例：数据源 `Properties.InstanceId` 用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 取创建资源的已核实输出属性，引用形成隐式依赖，保证先创建后查询。
  - 查询外部已有实例：实例 ID 由调用方提供，通常经 `String` 参数 `Ref` 传入。
- 输出方向：创建资源经 `Fn::GetAtt` 暴露 `InstanceId` 等属性；查询资源经 `Fn::GetAtt` 暴露 `Instance` 属性，供 `Outputs` 等引用。
- `InstanceType` 为 `Follower`（只读从实例）时涉及主实例与 `LeaderInstanceId`；该条件必填关系未被现有离线证据确认，使用前查询官方 schema 核实。

## 命名与引用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本条为通用规则，不固化任何具体场景的 ID；本页占位符（如 `<实例逻辑ID>`）仅用于结构示例，生成模板时必须替换为用户指定或符合题意的实际逻辑 ID。修改已有模板时，保留用户指定的命名及未授权改动的部分。
- `Ref`：可引用模板中已声明资源的逻辑 ID、已声明参数名，或支持的 ROS 伪参数。
- `Fn::GetAtt`：只能获取已声明资源的合法输出属性，属性名须在该资源类型的输出属性列表内；参数与伪参数不能作为被取属性的资源。
- 两者合法目标集合不同，必须分别适用，不得混用或合并为同一组合法目标。
- 用户明确指定的 `Ref` / `Fn::GetAtt` 表达式与引用目标须逐项核对并按其书写，即使本页示例使用另一种有效写法。

## ALIYUN::Hologram::Instance（创建实例）

以下字段均位于 `Resources.<逻辑ID>.Properties` 下，属于资源属性层，不是参数或输出。

### 必填属性

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `Endpoints` | list | 域名列表（类型与含义经摘要核实）。可传入字面量列表，或经 `Json` 类型参数 `Ref` 绑定（通用 ROS 参数机制）；列表项内部结构未在摘要中给出（待核实），不得凭字段名推断列表项字段。 |
| `InstanceName` | string | 实例名称。 |
| `InstanceType` | string | 实例类型，AllowedValues：`Standard`（通用型）、`Follower`（只读从实例）、`Warehouse`（计算组型）、`Shared`（共享，摘要描述未展开，待核实）。 |
| `PaymentType` | string | 付费类型，AllowedValues 见下方两组别名。 |
| `ZoneId` | string | 可用区 ID。 |

`PaymentType` 的官方 AllowedValues 为两类计费方式的枚举别名，取值必须落在下列范围内：
- 后付费类：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`、`postPaid`
- 预付费类：`Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`、`prePaid`

### 可选属性与条件约束

仅在用户要求或条件必填时写入，不主动补齐可选默认值；启用条件如下。

| 属性 | 类型 | 说明与适用条件 |
| --- | --- | --- |
| `AutoPay` | boolean | 是否自动支付，默认 `true`；`false` 仅生成订单不支付。摘要描述截断，完整适用条件以官方文档为准（待核实）。 |
| `Cpu` | integer | 实例规格（计算核数）。摘要示例：8 核 32 GB（计算节点数 1）、16 核 64 GB（计算节点数 1）、32 核 128 GB（后续描述截断）；完整规格列表与计算节点对应关系被截断（待核实）。 |
| `StorageSize` | integer | 标准存储空间，单位 GB；后付费（`PostPaid` 及其同义取值）实例忽略此参数。 |
| `ColdStorageSize` | integer | 低频存储空间，单位 GB；后付费（`PostPaid` 及其同义取值）实例忽略此参数。 |
| `Duration` | integer | 购买时长，AllowedValues：`1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 24, 36, 60`；`PaymentType` 为后付费（`PostPaid` 及其同义取值）时无需指定。 |
| `PricingCycle` | string | 计费周期，AllowedValues：`Month`（按月）、`Hour`（按小时）；预付费（`PrePaid` 及其同义取值）仅支持 `Month`，后付费（`PostPaid` 及其同义取值）仅支持 `Hour`。 |
| `GatewayCount` | integer | 网关节点数量。 |
| `InitialDatabases` | string | 初始化数据库，多个数据库名用英文逗号 `,` 分隔。 |
| `LeaderInstanceId` | string | 主实例 ID。与 `InstanceType=Follower` 的条件必填关系未被离线证据确认（待核实）。 |
| `ProductCode` | string | 产品代码。 |
| `ResourceGroupId` | string | 资源组 ID。 |
| `ScaleType` | string | 变配类型，AllowedValues：`UPGRADE`（升配）、`DOWNGRADE`（降配）；升配目标规格不能低于原规格（摘要截断，完整约束以官方文档为准，待核实）。 |
| `Tags` | list | 实例标签，最多 20 项（`Length.Max = 20`）。列表项内部结构未被摘要覆盖（待核实），不得凭字段名推断嵌套层级。 |

### 输出属性（`Fn::GetAtt` 合法属性）

`AutoRenewal`、`ColdStorageSize`、`CommodityCode`、`ComputeNodeCount`、`Cpu`、`CreateTime`、`EnableHiveAccess`、`Endpoints`、`ExpirationTime`、`GatewayCount`、`GatewayCpu`、`GatewayMemory`、`InstanceId`、`InstanceName`、`InstanceOwner`、`InstanceType`、`Memory`、`PaymentType`、`ResourceGroupId`、`StorageSize`、`SuspendReason`、`Tags`、`Version`、`ZoneId`。

`Ref` 对该资源的返回值离线摘要未说明（待核实）；需要实例 ID 时优先使用已核实的 `Fn::GetAtt` `InstanceId`。

## DATASOURCE::Hologram::Instance（查询实例）

### 属性（Properties）

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `InstanceId` | string | 是 | 要查询的实例 ID。 |
| `RefreshOptions` | string | 否 | 栈更新时数据源的刷新策略，AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源（摘要描述截断），`Always` 完整语义与默认值未给出（待核实）。 |

### 输出属性

仅 `Instance`，通过 `Fn::GetAtt` `<逻辑ID>.Instance` 获取。现有摘要只给出属性名，未给出其类型与内部结构（待核实）；不得假定其为对象或凭字段名推断子字段路径，需要取值细节或嵌套路径时先查询官方 DATASOURCE 文档或 GetResourceType 确认。

### 易错差异

- 不要把 `ALIYUN::Hologram::Instance` 的扁平输出属性（如 `InstanceName`、`InstanceType`）套用到该数据源的 `Fn::GetAtt`；该数据源唯一合法输出属性是 `Instance`，不得凭记忆或其他数据源类推属性名。
- 对该数据源使用 `Ref` 的返回值语义未在离线证据中给出（待核实）；用户明确指定 `Ref` 表达式时按用户要求书写，返回值语义需确认时查询官方文档。

## 典型场景：创建实例并用数据源查询

先用 `ALIYUN::Hologram::Instance` 创建实例，再用 `DATASOURCE::Hologram::Instance` 查询其信息并输出。创建侧显式声明全部必填属性；`Endpoints` 为 list，可绑定 `Json` 类型参数，其余必填属性为 string，可绑定 `String` 参数（参数需在 `Parameters` 中声明）。最短局部示例（尖括号为占位符，仅示意结构，非完整模板；实际逻辑 ID 与参数名以用户指定为准）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::Hologram::Instance",
      "Properties": {
        "Endpoints": { "Ref": "<Endpoints参数名>" },
        "InstanceName": { "Ref": "<实例名称参数名>" },
        "InstanceType": { "Ref": "<实例类型参数名>" },
        "PaymentType": { "Ref": "<付费类型参数名>" },
        "ZoneId": { "Ref": "<可用区参数名>" }
      }
    }
  }
}
```

下方 JSON 为局部示例，尖括号内的名称须替换。数据源引用新建实例的 `InstanceId`，形成“先创建、后查询”依赖；输出引用数据源结果（输出也可直接取创建资源的已核实属性，如 `ZoneId`）：

```json
{
  "Resources": {
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::Hologram::Instance",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "Instance"] }
    }
  }
}
```

- 查询已有实例时，把 `InstanceId` 改为 `{ "Ref": "<参数名>" }`，实例 ID 由调用方提供。
- 用户要求按参数取值启用或跳过资源/输出时：在 `Conditions` 段用 `Fn::Equals` 比较 `{ "Ref": "<参数名>" }` 与字面值定义条件，并在资源与输出上设置 `Condition` 字段；仅在用户要求时添加。
- 其余属性仅在用户要求或条件必填时补充，并满足上表条件约束；交付前按下文完成离线校验，不宣称云端执行结果。

## 通用模板规则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力可介绍，但须写明启用条件，启用时显式写入。
- 用户文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。
- 参数元数据（如 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata`）位于 `Parameters` 下对应参数定义内，只按用户明确指定的字段和值填写。
- 用户要求参数由调用方提供（必填）时，不为参数设置 `Default`。`Required` 是否为 ROS 参数定义的有效字段未被现有离线证据确认（待核实），用户未指定时不主动写入，也不添加其他未经确认有效的额外字段。
- 常用嵌套字段应写明所属资源和完整属性路径，区分 `Properties`、配置对象与列表项；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 本页资源类型约束仅适用于涉及的 Hologres 资源；不得据此删除模板中既有非目标资源。
- 单个场景的取值选择（如某规格、某付费方式）不能推广为产品的全局限制。
- 任务必需但本页未确认的字段，应查询目标官方 GetResourceType schema 或官方文档；无法确认时在交付说明中标注“待核实”并说明查询目标，不得写入未核实的参数取值、计费/部署能力或云端执行结果。

## 查询顺序与临时失败处理

1. 优先使用随任务提供的离线官方产品知识（字段摘要与来源 URL）。
2. 字段不足或被截断时，用 `aliyun_api_doc` 查询 ROS/GetResourceType 资源元数据；若环境提供 `aliyun_api` 工具，也可直接调用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`。ROS OpenAPI 版本为 `2019-09-10`（GetResourceType、ValidateTemplate 等 ROS 接口通用）。ROS 资源类型为全局资源，查询任一地域即可，不必遍历地域。
3. 仍不足时，用 `aliyun_doc_search` 检索官方产品文档（ROS 传 `category_id=28850`）。

- 上述查询工具未随环境提供时，直接使用本页已核实字段，未覆盖项标注“待核实”。遇到临时故障（如 ROS/GetResourceType 或 ROS/ValidateTemplate 元数据暂时不可用、文档搜索 DNS 解析失败）：短暂等待后对同一工具调用重试一次；仍失败则如实报告临时故障，改用本页已核实字段，未覆盖项标注“待核实”并说明查询目标（对应官方文档 URL 或 GetResourceType），不得把临时不可用的 API 当作不支持，也不得据此虚构字段值。
- 工具报“输入无效”（input is invalid）属于调用参数错误，不是临时故障：按工具 schema 核对并修正 product、action、version、region 与参数后重新调用；无法修正时改用本页已核实字段，未覆盖项标注“待核实”，不得对同一错误调用盲目重试。
- 不无限重试、不重复读取未变化内容，控制 token 与时间开销。

## 校验、待核实项与官方来源

- 交付前离线校验：模板为合法 JSON/YAML 且可解析；必填属性齐全；属性名、枚举取值与范围同官方 schema 一致（枚举在 AllowedValues 内）；`Ref` / `Fn::GetAtt` 目标合法且 `Fn::GetAtt` 属性名在对应资源的输出属性列表内；用户指定的逻辑 ID、参数名与引用表达式逐项保留。
- 环境提供 ROS `ValidateTemplate` 执行工具时可用其校验模板；工具或其元数据查询不可用（含按上节重试一次后仍临时失败）时，以离线校验为准，不得宣称云端校验或部署已执行。离线校验仅证明模板结构与字段一致性，不代表库存、权限、部署或运行时健康已验证；实际创建与查询结果以云端执行为准。
- 计费相关字段仅描述 schema 语义，不构成计费或部署能力承诺。资源字段可能随 schema 版本变化，未覆盖字段与版本差异使用前查询目标官方 schema。
- 待核实项（需要时查询官方 schema/文档）：`Cpu` 完整规格列表与计算节点对应关系；`Endpoints` 与 `Tags` 列表项结构；`AutoPay` 与 `ScaleType` 完整适用条件；`Shared` 完整描述；`Follower` 与 `LeaderInstanceId` 的条件必填关系；DATASOURCE 输出 `Instance` 的类型与内部结构；`RefreshOptions` 的 `Always` 语义与默认值；两类资源的 `Ref` 返回值；参数定义中 `Required` 字段的有效性（官方 ROS 模板参数文档）。
- 官方来源：
  - `ALIYUN::Hologram::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance
  - `DATASOURCE::Hologram::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-hologram-instance

字段依据官方 ROS 文档离线摘要（GetResourceType 属性摘要）；摘要中截断或未展开的内容已在正文标注核实方式。
