# 云防火墙（Cloud Firewall）ROS 产品参考

本页地址：`knowledge://clouds/aliyun/products/cloudfw/cloudfw.md`。覆盖 `ALIYUN::CLOUDFW::Instance`（云防火墙实例）与 `DATASOURCE::CLOUDFW::AddressBook`（地址簿数据源），依据官方 ROS 资源文档与离线 GetResourceType 属性摘要整理，来源 URL 见各资源节。

适用性：本页约束仅适用于上述两个资源类型，其他 CLOUDFW 资源类型未覆盖，使用前应查询官方 schema；不得据此删除或改写模板中其他既有资源。本页知识用于模板生成与离线校验，不代表已验证云端库存、购买权限、部署或运行时健康。摘要未覆盖的字段语义、截断描述与版本差异，应在生成模板前查询对应官方文档或 ROS `GetResourceType` schema 确认；无法确认时明确说明，不得臆造取值。

覆盖补充：本页另覆盖 `ALIYUN::CLOUDFW::AllFwSwitch`（为指定云防火墙实例开启全部防火墙防护开关），字段、依赖、输出与完整示例见下文 [ALIYUN::CLOUDFW::AllFwSwitch](#aliyuncloudfwallfwswitch) 节。上文“两个资源类型”指最初整理的 `ALIYUN::CLOUDFW::Instance` 与 `DATASOURCE::CLOUDFW::AddressBook`，本页合计覆盖三个资源类型；上文适用性与校验边界对三者同样生效，各资源约束仅适用于对应资源类型，其他未覆盖的 CLOUDFW 类型仍须查询官方 schema，其余边界不变。

## 导航

- [查阅顺序与重试](#查阅顺序与重试)
- [资源关系与引用规则](#资源关系与引用规则)
- [ALIYUN::CLOUDFW::Instance](#aliyuncloudfwinstance)
- [ALIYUN::CLOUDFW::AllFwSwitch](#aliyuncloudfwallfwswitch)
  - [完整 ROS 示例：实例 ID 由调用方提供](#完整-ros-示例实例-id-由调用方提供)
- [DATASOURCE::CLOUDFW::AddressBook](#datasourcecloudfwaddressbook)
- [典型场景示例](#典型场景示例)
  - [最小条件控制与输出引用示例](#最小条件控制与输出引用示例)
- [通用模板约束与必要校验](#通用模板约束与必要校验)

## 查阅顺序与重试

1. 先查本页获取资源类型、必填属性、取值约束与输出属性，避免重复检索。
2. 本页未覆盖、存在版本差异或任务必需的字段，用 `aliyun_api` 查询 ROS `GetResourceType` 确认：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型>"})`，如 `ResourceType` 传 `ALIYUN::CLOUDFW::Instance`。ROS 资源类型为全局资源，任意地域查询结果相同，无需遍历地域。
3. 需要官方使用说明或示例时用 `aliyun_doc_search` 检索（ROS 文档传 `category_id=28850`）；检索摘要不够时用 `web_fetch` 获取完整官方文档。来源 URL 仅记录出处，已提供的离线官方知识可直接使用，无需联网。
4. ROS 通用模板能力（条件部署、函数、嵌套栈等）见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数规范（`AssociationProperty`、`Label`、`Default` 与 `AllowedValues` 取舍）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。本页只覆盖 CLOUDFW 产品字段，不重复通用规范。

临时故障处理：

- 在线查询出现临时故障（如文档搜索 DNS 解析失败、`GetResourceType` 元数据临时不可用）时，短暂等待后对同一调用原样重试一次；仍失败则如实报告临时故障，不得据此判定 API 不支持或资源类型不存在，也不得改用臆造字段或猜测值。
- 文档搜索出现临时网络错误时，可回退到本页已核实字段并注明来源，不要反复重试。

工具可用性：若当前环境未提供在线 API 执行工具（如 `aliyun_api`），不要尝试在线 `ValidateTemplate` 或部署调用；改用本地 JSON 解析按下文“交付前离线校验”清单完成校验，并在交付说明中如实注明校验方式。工具缺失不属于临时故障，无需重试等待。

## 资源关系与引用规则

- `ALIYUN::CLOUDFW::Instance` 创建云防火墙实例，唯一必填属性为 `PayType`；本摘要确认的输出属性为 `InstanceId`。
- `DATASOURCE::CLOUDFW::AddressBook` 按 `GroupUuid` 只读查询一个**已存在**的地址簿，不创建地址簿；`GroupUuid` 必须指向云端已有地址簿，由调用方提供，不得填写臆造 UUID。
- 两者无创建依赖，可独立声明：`GroupUuid` 不是 `Instance` 的输出属性，不得虚构从 `Instance` 取 `GroupUuid` 等不存在的引用。
- `GroupUuid` 可经 `Ref` 引用已声明参数、直接提供字面 UUID，或经 `Fn::GetAtt` 取自其他已声明资源的合法输出属性；后者会形成对该资源的依赖。
- 地址簿数据源的输出（如 `AddressList`、`GroupName`）可供访问控制策略等下游配置引用。地址簿创建资源与访问控制策略资源的类型及字段不在本离线摘要覆盖范围内，用户要求时须查询官方 ROS 资源目录与 schema 确认，不臆造类型名或字段。
- `ALIYUN::CLOUDFW::AllFwSwitch` 为 `InstanceId` 对应的云防火墙实例开启全部防火墙防护开关，不创建实例；目标实例必须已存在（由同栈 `ALIYUN::CLOUDFW::Instance` 创建，或由调用方提供已有实例 ID）。
- `AllFwSwitch` 的 `InstanceId` 可为字面实例 ID、经 `Ref` 引用已声明的 String 参数（调用方提供），或经 `Fn::GetAtt` 取自同栈已声明 `ALIYUN::CLOUDFW::Instance` 的输出属性 `InstanceId`；后者形成先实例、后开关的创建依赖。不得引用未声明的实例或臆造实例 ID；`InstanceId` 不是 `DATASOURCE::CLOUDFW::AddressBook` 的输出属性，不得从地址簿数据源取实例 ID。
- `AllFwSwitch` 的输出：离线 GetResourceType 摘要未确认该资源的任何 `Fn::GetAtt` 输出属性（可用输出属性列表为空）；模板 Outputs 引用该资源用 `{"Ref": "<该资源逻辑ID>"}`，不得虚构 `Fn::GetAtt` 属性名。摘要未说明 `Ref` 对该资源的具体返回值，不要断言其语义，以官方资源文档为准。
- `Ref` 与 `Fn::GetAtt` 的合法目标集合不同，不得合并表述或混用：
  - `Ref`：可引用已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
  - `Fn::GetAtt`：只能获取**已声明资源**（含数据源资源）的合法输出属性，属性名必须在该资源官方输出列表内；参数与伪参数不能作为被取属性的对象。
- 逻辑 ID 保留（通用约束）：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。引用表达式中的逻辑 ID 必须与 `Resources` / `Parameters` 中声明的完全一致。

## ALIYUN::CLOUDFW::Instance

创建云防火墙实例。属性均为顶层 `Properties` 字段，无嵌套配置对象；输出属性用于 `Fn::GetAtt`，与 `Properties` 不可混用。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `PayType` | string | 是 | 计费方式。语义值 `PayAsYouGo`（按量付费）、`Subscription`（包年包月）。AllowedValues 完整枚举：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`（含后付费/预付费别名）。用户指定的合法取值应逐字保留。 |
| `AccountNum` | integer | 否 | 多账号统一管控的成员账号数量；摘要未给出范围约束 |
| `AclExtension` | integer | 否 | 范围 0–50000；版本默认访问控制授权规格不足时购买的全局扩展规格 |
| `AutoPay` | boolean | 否 | 是否自动支付账单 |
| `AutoRenew` | boolean | 否 | 预付费实例是否自动续费，仅对预付费（`Subscription`）实例有意义 |
| `Bandwidth` | integer | 否 | 范围 10–15000，单位 Mbps；公网处理能力 |
| `IgnoreExisting` | boolean | 否 | 是否忽略已存在的云防火墙实例；为 `False` 时 ROS 执行唯一性检查，实例已存在会报错（摘要此处截断，完整语义见官方文档） |
| `IpNum` | integer | 否 | 范围 20–4000；可防护公网 IP 数量；`Spec` 为 `PremiumVersion` 时范围 20–1000 |
| `LogAnalysis` | boolean | 否 | 实例默认含 7 天免费日志存储与审计；需要更长存储时间或满足特定要求时启用（摘要截断，完整启用条件见官方文档） |
| `LogStorage` | integer | 否 | 范围 1000–500000；日志存储容量。官方购买参考：10M 公网带宽、存储 6 个月日志建议购买 1000GB |
| `MultiAccountManagement` | boolean | 否 | 企业多账号集中管理（资产清点、ACL 策略、攻击防护等；摘要截断） |
| `NatBandwidth` | integer | 否 | 范围 0–1000；NAT 防火墙处理的私网流量带宽；高级版默认不包含，其余版本默认情况摘要截断，以官方文档为准 |
| `NatFirewallNum` | integer | 否 | 范围 0–20；需开启 NAT 防火墙的 NAT 网关实例数量，每个 NAT 网关实例对应一个 NAT 防火墙实例 |
| `Period` | integer | 否 | AllowedValues：1、2、3、6（并集）；实际合法值取决于 `PeriodUnit`：`Month` → 1、3、6；`Year` → 1、2、3 |
| `PeriodUnit` | string | 否 | AllowedValues：`Month`、`Year`；订购时长单位，默认 `Month` |
| `Spec` | string | 否 | AllowedValues：`PremiumVersion`、`EnterpriseVersion`、`UltimateVersion`；云防火墙版本 |
| `VpcBandwidth` | integer | 否 | 范围 1000–15000，单位 Mbps；VPC 网络处理能力 |
| `VpcFirewallNum` | integer | 否 | 范围 2–500；受防护 VPC 数量；官方摘要原文注明 `spec = "premium_version"`（高级版）时忽略，对应枚举值 `PremiumVersion` |

条件约束与易错差异：

- `Period`、`PeriodUnit`、`AutoRenew` 为包年包月（预付费）相关字段，配合 `PayType` 为 `Subscription` 时按用户要求使用；`Period` 取值 2 仅在 `Year` 下合法，6 仅在 `Month` 下合法，1、3 两种单位均合法。
- `IpNum` 上限、`VpcFirewallNum` 是否生效、`NatBandwidth` 默认包含情况随 `Spec` 版本不同；涉及版本差异时先核对官方 schema。
- `Bandwidth`（下限 10）与 `VpcBandwidth`（下限 1000）范围不同，勿混用。
- `PayType` 经 String 参数传入时，参数不设 `Default`（由调用方提供）；参数元数据按 ROS 通用参数规范处理：付费类型参数可用 `AssociationProperty: ChargeType`（template-parameters.md 高频参考表）并添加中英文 `Label`。这属于参数元数据，不属于“主动补齐可选默认值”。
- 参数级 `AllowedValues` 与资源属性枚举是两层约束：`PayType` 官方枚举含后付费/预付费别名，若设置参数级枚举须完整覆盖官方 AllowedValues，否则可能拒绝调用方传入的合法别名；是否设置按任务要求决定，不是产品全局禁止。

输出属性（`Fn::GetAtt` 可取）：`InstanceId`（实例 ID），可供模板 Outputs 引用。本摘要仅确认 `InstanceId`；如需其他输出属性，先查询官方 schema，未确认不得写入。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-instance

## ALIYUN::CLOUDFW::AllFwSwitch

开启所有防火墙开关：为 `InstanceId` 对应的云防火墙实例一键开启全部防火墙防护开关，不创建实例。属性均为顶层 `Properties` 字段，无嵌套配置对象。本页离线 GetResourceType 摘要仅确认 `InstanceId` 一个属性；其他属性与其他部署模式的条件必选项未覆盖，任务必需时先查询官方 schema（`GetResourceType` 或官方资源文档）确认，不得凭资源名或 API/SDK 参数推断 ROS 字段。本页知识仅用于模板生成与离线校验，不验证云端开关实际状态或防护效果。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `InstanceId` | string | 否（摘要标记可选） | 云防火墙实例 ID；摘要未给出枚举或范围约束。目标实例须已存在：由同栈 `ALIYUN::CLOUDFW::Instance` 创建，或由调用方提供已有实例 ID。任务要求指定实例时须显式提供；省略时的行为语义摘要未给出，需要省略时先核对官方文档，不得假定默认指向某个实例；更新行为摘要未覆盖，涉及堆栈更新时先查询官方 schema 确认 |

条件约束与资源依赖：

- `InstanceId` 合法来源三种：字面实例 ID（实例已存在）、`{"Ref": "<参数名>"}` 引用已声明的 String 参数（由调用方提供时不设 `Default`）、`{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 取自同栈已声明 `ALIYUN::CLOUDFW::Instance`（ROS 自动形成先实例、后开关的创建依赖）。经参数传入已有实例 ID 时无栈内创建依赖，但实例须已在云端存在，本页不验证云端库存。`Fn::GetAtt` 只能以已声明资源为对象，参数与伪参数不能作为被取属性的对象。
- `InstanceId` 不是 `DATASOURCE::CLOUDFW::AddressBook` 的输出属性，不得从地址簿数据源取实例 ID。
- 输出属性：离线摘要未确认该资源的任何 `Fn::GetAtt` 输出属性（可用输出属性列表为空）。模板 Outputs 用 `{"Ref": "<该资源逻辑ID>"}` 引用已声明的该资源，不得写入未确认的 `Fn::GetAtt` 属性名。`Ref` 对该资源的具体返回值摘要未说明，不要断言其语义，以官方资源文档为准。如后续版本新增输出属性，先查询官方 schema 确认，未确认不得写入。
- 离线校验：该资源按本摘要无必填属性；`InstanceId` 出现时应为字符串字面值或合法引用表达式；每个资源仍须显式写出 `Properties`。
- 示例导航：完整可交付模板见下文“完整 ROS 示例：实例 ID 由调用方提供”；按参数取值决定是否开启开关、并让输出跟随同一条件的最小片段见下文“最小条件控制与输出引用示例”。两者可按任务要求二选一，条件启用不是本资源的强制约束。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudfw-allfwswitch

### 完整 ROS 示例：实例 ID 由调用方提供

场景：云防火墙实例已存在（不由本模板创建），调用方经 String 参数提供实例 ID，模板声明一个 `ALIYUN::CLOUDFW::AllFwSwitch` 开启所有防火墙开关。下例为按本公开示例任务指定命名编写的完整模板：逻辑 ID `Primary`、参数 `PrimaryInstanceId`、输出 `PrimaryResult` 均为该任务指定的命名，不构成通用命名建议；实际业务模板必须逐字保留用户指定的命名。仅使用指定资源、属性与输出，参数由调用方提供、不设默认值：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryInstanceId": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::CLOUDFW::AllFwSwitch",
      "Properties": {
        "InstanceId": { "Ref": "PrimaryInstanceId" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Ref": "Primary" }
    }
  }
}
```

输入与适用性说明：

- `PrimaryInstanceId`：`Type: String`，无 `Default`，部署时由调用方提供已有云防火墙实例的 ID；该实例须已在云端存在。本例不创建实例，无栈内创建依赖，也不含地址簿或访问控制策略资源。
- `Primary.Properties.InstanceId` 经 `{"Ref": "PrimaryInstanceId"}` 引用已声明参数；`InstanceId` 在 schema 层面可选，此处按任务要求显式提供；资源显式写出 `Properties`。
- 输出 `PrimaryResult` 使用 `{"Ref": "Primary"}` 引用已声明资源，属合法 `Ref` 目标；摘要未确认该资源的 `Fn::GetAtt` 输出属性，不得把输出改写为未验证的 `Fn::GetAtt` 表达式。
- 若实例由同模板 `ALIYUN::CLOUDFW::Instance` 创建，`InstanceId` 应改为 `Fn::GetAtt` 引用该实例资源的 `InstanceId` 输出（逻辑 ID 以用户指定为准），形成创建依赖；该变体不属于本示例。本例仅含任务要求的资源、属性与输出，不主动补齐可选默认值，也不包含未要求的条件；仅用于模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## DATASOURCE::CLOUDFW::AddressBook

按 UUID 只读查询已存在的地址簿。属性均为顶层 `Properties` 字段。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `GroupUuid` | string | 是 | 要查询的地址簿 UUID，地址簿须已存在，由调用方提供，常经参数 `Ref` 传入 |
| `RefreshOptions` | string | 否 | AllowedValues：`Always`、`Never`；堆栈更新时数据源资源的刷新策略。摘要仅给出 `Never` 的部分描述（堆栈更新时从不刷新数据源）且描述截断，两种取值的完整语义以官方文档为准 |

输出属性（`Fn::GetAtt` 可取）：`AddressList`、`AddressListCount`、`AutoAddTagEcs`、`Description`、`GroupName`、`GroupType`、`GroupUuid`、`ReferenceCount`、`TagRelation`、`Tags`。

以上属性均可从已声明的该数据源资源获取，供模板 Outputs 或下游策略类配置引用；不得获取列表之外的属性名。复合输出（如 `AddressList`、`Tags`）的内部结构以官方 schema 为准。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook

## 典型场景示例

场景：创建云防火墙实例，并通过数据源查询已有地址簿供访问控制策略引用。实例与数据源相互独立，数据源不引用实例资源，`GroupUuid` 由参数提供。下例为最短局部结构示例，尖括号均为占位符，实际模板必须逐字使用用户指定的逻辑 ID 与参数名；示例仅含必填属性，不主动补齐可选默认值：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::CLOUDFW::Instance",
      "Properties": { "PayType": { "Ref": "<计费方式参数名>" } }
    },
    "<地址簿数据源逻辑ID>": {
      "Type": "DATASOURCE::CLOUDFW::AddressBook",
      "Properties": { "GroupUuid": { "Ref": "<地址簿UUID参数名>" } }
    }
  },
  "Outputs": {
    "<实例输出名>": { "Value": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] } },
    "<地址簿输出名>": { "Value": { "Fn::GetAtt": ["<地址簿数据源逻辑ID>", "AddressList"] } }
  }
}
```

依赖与输出说明：

- 实例的 `PayType`、数据源的 `GroupUuid` 通过 `Ref` 引用已声明参数；参数由调用方提供时不设默认值。`PayType` 也可直接取合法枚举字面值（如 `PayAsYouGo`），`GroupUuid` 也可由调用方直接提供字面 UUID。
- 数据源依赖云端已存在的地址簿，与实例资源无直接依赖。
- 模板 Outputs 可引用：实例的 `InstanceId`；数据源上节列出的全部输出属性（如 `GroupUuid`、`AddressList`、`GroupName` 等）。
- 若用户要求包年包月，`PayType` 取 `Subscription`，并按用户要求提供 `Period`、`PeriodUnit` 等属性；未要求时不主动补齐可选默认值。
- 访问控制策略引用地址簿时，策略资源类型与字段须另行核对官方 schema，本页不给出未验证的策略属性。

### 最小条件控制与输出引用示例

场景：仅当调用方选择启用时创建防火墙开关资源，并在同一条件下输出对该资源的引用。下例为最小局部结构（非完整模板），尖括号均为占位符，实际模板必须逐字使用用户指定的逻辑 ID、参数名、条件名与输出名；是否启用条件由任务要求决定，不是产品全局约束：

```json
{
  "Parameters": {
    "<实例ID参数名>": { "Type": "String" },
    "<启用开关参数名>": { "Type": "String", "AllowedValues": ["true", "false"] }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [ { "Ref": "<启用开关参数名>" }, "true" ] }
  },
  "Resources": {
    "<开关逻辑ID>": {
      "Type": "ALIYUN::CLOUDFW::AllFwSwitch",
      "Condition": "<条件名>",
      "Properties": { "InstanceId": { "Ref": "<实例ID参数名>" } }
    }
  },
  "Outputs": {
    "<开关输出名>": {
      "Condition": "<条件名>",
      "Value": { "Ref": "<开关逻辑ID>" }
    }
  }
}
```

输入与引用核对要点：

- `Conditions` 定义在模板顶层；`Fn::Equals` 的操作数依次为 `{"Ref": "<参数名>"}` 与目标字面值，任务指定函数与操作数顺序时按任务逐项写入并核对。若任务要求为参数的每个允许取值分别声明条件，即使部分条件暂无资源或输出引用，也逐项写入 `Conditions` 并核对。
- 资源与引用它的输出声明同一 `Condition`，条件名须已在 `Conditions` 中声明；引用条件创建资源的输出必须与资源使用相同条件，条件不满足时资源不创建、对应输出同样跳过，避免引用不存在的资源。
- `<启用开关参数名>` 与 `<实例ID参数名>` 均由调用方提供，不设 `Default`；`AllowedValues` 按任务要求设置，示例中的 `true`/`false` 仅为示意取值。
- 参数声明完整性：`<实例ID参数名>` 与 `<启用开关参数名>` 一样，必须在同一模板的 `Parameters` 中声明（上例已声明为 `Type: String`，由调用方提供、不设 `Default`），否则 `Properties.InstanceId` 的 `Ref` 指向未声明参数，交付前离线校验第 1、4 项不通过。若实例改由同栈 `ALIYUN::CLOUDFW::Instance` 创建，可把 `InstanceId` 写成 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}` 并省去该参数，此时形成先实例、后开关的创建依赖。
- 条件取值与依赖一致性：`Fn::Equals` 用于比较的字面值应与该参数 `AllowedValues` 中的取值逐字一致（示例为 `"true"`），否则条件可能永远不成立；被引用的实例资源若也声明了 `Condition`，须保证开关资源创建时实例必然创建（例如两者使用同一条件），否则会出现引用未创建资源的分支。这两点属模板自身一致性检查，不改变本产品字段约束。
- 输出用 `Ref` 引用已声明的开关资源；摘要未确认 `ALIYUN::CLOUDFW::AllFwSwitch` 的 `Fn::GetAtt` 输出属性，不得改写为未确认的 GetAtt。若改为输出实例 ID，`Fn::GetAtt` 只能取已声明 `ALIYUN::CLOUDFW::Instance` 资源的 `InstanceId`。
- 条件部署属 ROS 通用能力，通用语法见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 本例与上文其他示例均为局部片段：落成完整模板时须补充 `"ROSTemplateFormatVersion": "2015-09-01"`，并声明所有被 `Ref` 引用的参数（含实例 ID 参数），确保 `Parameters` / `Resources` / `Outputs` 声明与引用一致；片段中未展示的声明不代表可以省略。

## 通用模板约束与必要校验

- 最小补齐：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `PeriodUnit` 默认 `Month` 属知识性说明，不构成自动补齐的理由）；每个资源显式写出 `Properties`。本页仍介绍常用可选能力及其启用条件，供用户明确要求时选用。
- 命名保留：用户指定的命名及未授权改动的部分必须保留；参数名、输出名同样逐字保留用户指定值；参数由调用方提供时不擅自设置 `Default`。本页占位符与示例名不构成命名建议。
- 显式落实：用户以文字指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也按用户要求显式写入。
- 参数元数据位置：`AssociationProperty`、`AssociationPropertyMetadata`、`Label`、`AllowedValues`、`Default` 等都是参数级字段，完整路径为 `Parameters.<参数名>.<字段名>`，既不是资源 `Properties` 字段，也不放在模板顶层；只按用户明确指定的字段与值填写，不主动添加未要求的元数据或默认值。取值与高频参考表见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)；任务必需而该页未覆盖时查询 ROS 官方参数文档确认，不臆造元数据取值。
- 条件启用：需按参数取值启用或跳过资源时，可定义 `Conditions`（如 `Fn::Equals` 比较 `{"Ref": "<参数名>"}` 与目标值），并在资源与相关输出上声明同一 `Condition`。条件与条件表达式属 ROS 通用能力，是否启用由任务要求决定，不是本产品的强制约束。
- 改动边界：本页资源类型约束仅适用于当前任务涉及的资源，不得据此删除模板中既有的其他非目标资源。
- 场景边界：单一场景的选择（如计费方式、是否启用条件）不得推广为产品全局限制。
- 未确认字段：任务必需但本页未覆盖或存在版本差异的字段，先查询目标官方 schema（`GetResourceType` 或官方资源文档）；无法确认时在交付中如实说明，不写未验证的参数值、部署能力或云端执行结果。

交付前离线校验：

1. JSON 可解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；`Resources` / `Parameters` / `Outputs` 中声明与引用一致。
2. 必填属性齐全：`ALIYUN::CLOUDFW::Instance` 的 `Properties.PayType`、`DATASOURCE::CLOUDFW::AddressBook` 的 `Properties.GroupUuid`。
3. 枚举与范围：`PayType`、`Spec`、`PeriodUnit`、`RefreshOptions` 在 AllowedValues 内；数值属性在对应 Range 内；`Period` 与 `PeriodUnit` 组合合法；`IpNum` 上限与 `Spec` 匹配。
4. `Ref` 目标为已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其官方输出列表内；两类目标分别核对，不得混用。
5. 用户指定的逻辑 ID、参数名、输出名逐字一致，未被改名、加后缀或以示例名替代；逐项核对用户指定的 `Ref` / `Fn::GetAtt` 表达式，即使本页示例是另一种有效写法，也按用户约束输出；条件与输出引用的逻辑 ID 与声明一致。
6. `ALIYUN::CLOUDFW::AllFwSwitch`：按本摘要无必填属性；`InstanceId` 如提供，须为字符串字面值、`Ref` 已声明参数/资源或合法 `Fn::GetAtt`（取自同栈 `ALIYUN::CLOUDFW::Instance` 的 `InstanceId`）；摘要未确认其 `Fn::GetAtt` 输出属性，模板中不得出现以它为对象的 GetAtt 表达式，结果输出核对为 `Ref` 引用该资源逻辑 ID；附带条件时，资源与输出上的 `Condition` 名须已在 `Conditions` 中声明且两者一致。

边界：以上为模板生成与离线校验层面的检查；不宣称库存、权限、部署或运行时健康已验证。
