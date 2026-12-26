# API 网关（API Gateway）ROS 产品参考

本页适用于编写与离线校验阿里云 ROS 原生模板（JSON/YAML，`ROSTemplateFormatVersion: 2015-09-01`），覆盖实例资源 `ALIYUN::ApiGateway::Instance` 与数据源 `DATASOURCE::ApiGateway::Instance`。字段、枚举与约束依据离线官方 ROS 资源文档及 `GetResourceType` 属性摘要核实（见[官方来源](#官方来源)），仅适用于本页列出的资源类型。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证；可用区与实例规格的可售情况应在部署前经官方渠道确认。

## 导航与查询顺序

- 本页地址：`knowledge://clouds/aliyun/products/apigateway/apigateway.md`
- ROS 模板结构与最佳实践（含条件部署、常用函数）：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数写法规范（AssociationProperty、Label、参数分组）：[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

1. 知识页用 `read_file` 按 `knowledge://` 绝对路径读取；先读本页获取已核实的资源关系、必填属性、枚举与条件约束，模板整体结构与参数写法见上述 ROS 页面。
2. 字段核对顺序：本页离线官方摘要 → 官方资源文档 → ROS `GetResourceType` 确认目标资源 schema。本页未覆盖的字段、被截断的约束或版本差异，查询官方渠道；无法确认时在交付说明中明确指出，不得臆造参数值。
3. `GetResourceType` 元数据提示 `temporarily unavailable` 时：短暂等待后对同一调用重试一次；仍失败则报告临时性失败，不要据此判定 API 不受支持或改用猜测值。
4. `aliyun_doc_search` 出现 DNS/网络错误（如 `Failed to search docs: [Errno -3] Temporary failure in name resolution`）属环境网络限制而非关键词错误：不要反复重试或循环换关键词搜索，改用本地知识页与离线官方资料继续，并标注未核实字段。
5. 可用区等动态数据通过 `DescribeZones` 等接口查询；接口参数与 ROS 属性层级无对应关系，不得直接搬入模板。
6. 模板写入后用 Python `json` 模块（`json.load` / `json.loads`）解析校验，并按[必要离线校验](#必要离线校验)逐项核对。

## 资源关系

- **调用方凭据**：要创建 API 密钥时先确认要调用的服务。传统 API 网关用 `ALIYUN::ApiGateway::App` 创建应用，自带默认密钥对，无独立密钥资源。`AppKey` 和 `AppSecret` 是可选输入，可用 `Fn::GetAtt` 引用，勿明文输出。已有应用可在应用详情添加密钥对，调用受保护的 API 还需授权到目标环境。
- `ALIYUN::ApiGateway::Instance`：创建 API 网关实例。必填属性 `HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 均须显式提供；`ZoneId` 必须是受支持的可用区，官方要求调用 `DescribeZones` 查询支持的可用区列表（本页不验证实际可用区库存）。
- `DATASOURCE::ApiGateway::Instance`：按必填属性 `InstanceId` 查询已有实例并返回只读属性，不创建或修改资源；输出属性集合与实例资源返回值不同（见[易错差异](#易错差异)）。
- 引用同模板创建的实例：数据源 `Properties.InstanceId` 设为 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，形成数据源对实例资源的隐式依赖，先创建实例、后查询数据源。
- 引用栈外已有实例：`Properties.InstanceId` 设为 `{"Ref": "<String参数逻辑ID>"}`，实例 ID 由调用方提供，此时模板内无依赖关系。

## ALIYUN::ApiGateway::Instance 实例资源

### 必填属性（Properties）

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `HttpsPolicy` | string | HTTPS 安全策略，枚举：`HTTPS2_TLS1_0`、`HTTPS2_TLS1_2`、`HTTPS1_1_TLS1_0` |
| `InstanceName` | string | 实例名称；离线摘要未给出额外长度或字符约束，需要时查询官方 schema |
| `InstanceSpec` | string | 实例规格，官方示例 `api.s1.small`；完整规格清单以官方文档为准 |
| `ZoneId` | string | 实例所属可用区，官方示例 `cn-beijing-MAZ2(f,g)`；受支持可用区通过 `DescribeZones` 查询，不要臆造可用区值 |

### 可选属性与启用条件

以下为常用可选能力；生成模板时仅在用户要求或条件必填时写入，不主动补齐可选属性或默认值（见[通用模板规则](#通用模板规则)）。

| 属性 | 类型 | 说明与条件 |
| --- | --- | --- |
| `ChargeType` | string | 实例计费方式：`PrePaid`（包年包月）、`PostPaid`（按量付费，默认）。schema `AllowedValues` 完整取值：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；生成时建议使用规范写法 `PrePaid` / `PostPaid` |
| `PricingCycle` | string | 包年包月计费周期，schema `AllowedValues`：`Month`、`Year`（描述文本中的小写 year/month 不是枚举值）；`ChargeType=PrePaid` 时条件必填 |
| `Duration` | number | 预付费购买时长，schema `AllowedValues`：1~9；`PricingCycle=Month` 时有效值 1~9；`Year` 分支的取值范围在离线摘要中被截断、未核实，使用前查询官方 schema |
| `AutoPay` | boolean | 是否开启续费自动支付；`True` 表示开启，官方提示需确保账户余额充足（说明原文被截断，完整前提以官方文档为准） |
| `DeletionForce` | boolean | 实例状态为 `START_FAILED` 时是否仍强制删除，默认 `false` |
| `Tags` | list | 实例标签，最多 20 项（`Length.Max=20`）。`Properties.Tags` 为列表，列表项为对象，完整路径 `Properties.Tags[i].Key`（必填）、`Properties.Tags[i].Value`；其余子字段约束以官方 schema 为准，不要按 API/SDK 标签参数推断 ROS 层级 |

`Duration` 与 `PricingCycle` 用于预付费（`PrePaid`）场景，取值随 `PricingCycle` 联动。

### 返回值（Fn::GetAtt 可用属性）

`Arn`、`EgressIpv6Enable`、`InstanceId`、`InstanceType`、`InternetEgressAddress`、`SupportIpv6`、`VpcEgressAddress`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。

- `InstanceId` 常用于数据源查询与栈输出。
- 返回值不含 `InstanceName`、`HttpsPolicy`、`ZoneId`、`InstanceSpec`、`AclId`；这些是输入属性或数据源输出，需要时通过 `DATASOURCE::ApiGateway::Instance` 查询获取。`InstanceType` 是输出属性，不是可写入的输入属性。

## DATASOURCE::ApiGateway::Instance 数据源

### 查询属性（Properties）

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `InstanceId` | string | 必填。待查询实例的 ID；可 `Ref` 已声明的 String 参数，或 `Fn::GetAtt` 已声明 `ALIYUN::ApiGateway::Instance` 资源的 `InstanceId` 返回值 |
| `RefreshOptions` | string | 可选。栈更新时数据源的刷新策略，`AllowedValues`：`Always`、`Never`；`Never` 表示栈更新时不刷新数据源。默认值与 `Always` 的完整语义在离线摘要中未给出，使用前查询官方 schema，不要臆断默认值 |

### 输出属性（Fn::GetAtt 可用）

`AclId`、`AclName`、`AclStatus`、`AclType`、`ClassicEgressAddress`、`CreateTime`、`EgressIpv6Enable`、`ExpiredTime`、`HttpsPolicy`、`InstanceId`、`InstanceName`、`InstanceRpsLimit`、`InstanceSpec`、`InstanceSpecAttributes`、`InstanceType`、`InternetEgressAddress`、`PaymentType`、`SupportIpv6`、`UserVpcId`、`UserVswitchId`、`VipTypeList`、`VpcEgressAddress`、`VpcIntranetEnable`、`VpcOwnerId`、`VpcSlbIntranetEnable`、`ZoneId`、`ZoneLocalName`。

`Fn::GetAtt` 的第一个元素必须是该数据源资源的逻辑 ID；输出值为查询结果，不代表数据源创建或变更了实例。

## 典型场景：创建实例并用数据源引用

实例的四个必填属性全部引用调用方提供的 String 参数；数据源以 `Fn::GetAtt` 获取该实例的 `InstanceId` 作为查询条件；输出用 `Fn::GetAtt` 读取数据源属性（如数据源独有的 `AclId`）。以下为最短局部结构示例，`<...>` 为占位符而非固定命名，实际模板须使用用户指定的逻辑 ID 并逐字保留：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::ApiGateway::Instance",
      "Properties": {
        "HttpsPolicy": { "Ref": "<HttpsPolicy参数>" },
        "InstanceName": { "Ref": "<InstanceName参数>" },
        "InstanceSpec": { "Ref": "<InstanceSpec参数>" },
        "ZoneId": { "Ref": "<ZoneId参数>" }
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::ApiGateway::Instance",
      "Properties": {
        "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "AclId"] }
    }
  }
}
```

该场景仅为一种典型用法，不构成产品全局限制：数据源的 `InstanceId` 也可来自参数或栈外已有实例；输出也可以直接使用实例资源的 `Fn::GetAtt` 属性（如 `InstanceId`）。

### 条件化资源与输出（可选能力）

需要环境或开关选择时，可在 `Conditions` 中用 `Fn::Equals` 比较 `{"Ref": "<参数逻辑ID>"}` 与候选值，并为相应资源和输出条目附加 `Condition`；`Condition` 的取值必须是 `Conditions` 中已声明的条件名，逐字引用，不得引用未声明的条件。条件为假时资源不创建、输出不生效。条件名、开关参数名与枚举值由用户指定，不是产品固定约束。条件定义片段（尖括号内为占位符）：

```json
{ "Fn::Equals": [ { "Ref": "<环境参数逻辑ID>" }, "<用户指定的枚举值>" ] }
```

## 通用模板规则

1. 命名保留：用户明确指定的资源逻辑 ID 应逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名与输出名同样逐字保留。本页示例名称仅用于说明结构。
2. `Ref` 合法目标：已声明的资源、已声明的参数、支持的 ROS 伪参数；伪参数的具体支持列表以 ROS 官方文档为准。
3. `Fn::GetAtt` 合法目标：仅限已声明资源的合法输出属性（资源返回值或数据源输出属性），形如 `["<资源逻辑ID>", "<属性名>"]`；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并或混用。
4. 属性最小补齐：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `ChargeType=PostPaid`、`DeletionForce=false`）；可以介绍常用可选能力，但须说明启用条件。用户明确指定的模式、版本或规格即使等于服务默认值，也要显式写入对应 ROS 属性。
5. 未确认字段：任务必需但离线材料无法确认的字段，查询目标官方 schema（`GetResourceType` 或官方资源文档）；仍无法确认时在交付中明确说明，不得虚构取值。不得凭字段名或 API/SDK 参数推断 ROS 层级；`Properties`、配置对象与列表项的归属以官方资源 schema 为准。
6. 控制台参数修饰（`AssociationProperty`、`Label`、参数分组等）属 ROS 参数规范，见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；具体关联取值未被官方来源覆盖时，先经官方渠道核实再写入，不得凭记忆猜测。
7. 范围边界：本页约束仅适用于所列 API 网关资源类型，不据此删除模板中既有的其他非目标资源。

## 易错差异

- 输出属性集混淆：`Arn` 仅实例资源可输出；`AclId`、`AclName`、`InstanceName`、`InstanceSpec`、`HttpsPolicy`、`ZoneId`、`PaymentType`、`InstanceRpsLimit`、`UserVpcId`、`UserVswitchId`、`ZoneLocalName` 等仅数据源可输出；两者共有 `InstanceId`、`InstanceType`、`EgressIpv6Enable`、`InternetEgressAddress`、`SupportIpv6`、`VpcEgressAddress`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。对实例资源取 `AclId` 等数据源独有字段会失败；取属性前先确认字段属于哪个资源类型的合法输出列表。
- `HttpsPolicy` 仅取三个已核实枚举值（如 `HTTPS2_TLS1_0`），不要写成 TLS1.2 等口语化值或虚构其他组合。
- `PricingCycle` 大小写：官方描述文本写作 `year`/`month`，但 schema `AllowedValues` 为 `Month`、`Year`，以 `AllowedValues` 为准。
- 包年包月联动：`ChargeType=PrePaid` 时必须提供 `PricingCycle`；`Duration` 取值范围依赖 `PricingCycle`，`Year` 分支须以官方文档核实。
- `ChargeType` 官方描述文本提及 router interface，为文案复制残留，与本资源不符；有效值与默认值以 schema 枚举为准（规范值 `PrePaid`/`PostPaid`，默认 `PostPaid`）。默认值除非用户要求，无需显式写入。
- `api.s1.small` 与 `cn-beijing-MAZ2(f,g)` 是官方示例，不是穷尽枚举；支持的可用区以 `DescribeZones` 返回为准。
- 数据源只做查询：`InstanceId` 必填且指向已存在实例；创建实例必须用 `ALIYUN::ApiGateway::Instance`。
- 本页是已核实字段摘要，不是完整 schema；未列出的字段不代表不存在。不要凭记忆或 API/SDK 参数追加属性；使用前查询官方 schema。

## 必要离线校验

- 模板为合法 JSON（Python `json` 模块解析通过），`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 必填属性齐全：实例资源的 `HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId`；数据源的 `InstanceId`；条件必填满足（`ChargeType=PrePaid` → `PricingCycle`）。
- 枚举与范围合法：`HttpsPolicy`、`ChargeType`、`PricingCycle`、`RefreshOptions` 取值在官方枚举或 `AllowedValues` 内；`Duration` 范围、`Tags` 数量上限（不超过 20）合规。
- 每个 `Ref` 目标是已声明资源、已声明参数或支持的伪参数；每个 `Fn::GetAtt` 的第一元素为已声明资源，第二元素在该资源返回值或数据源输出属性列表内。
- 用户指定的逻辑 ID、参数名、输出名及引用表达式逐字保留，逐项核对；要求条件执行时，资源与输出的 `Condition` 按用户要求一致设置，且引用的条件名已在 `Conditions` 中声明。
- 仅包含用户要求的资源与输出，未主动添加可选默认值。
- 以上仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991
- `DATASOURCE::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apigateway-instance

离线材料来自 ROS 资源目录与 `GetResourceType` 属性摘要，URL 为来源记录，本页字段按离线摘要核实、无需网络访问。被截断的说明（`Duration` 的 `Year` 分支、`AutoPay` 账户前提、`Tags` 子字段约束、`RefreshOptions` 默认值与完整语义）使用前应查询上述官方文档或 `GetResourceType`。