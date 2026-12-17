# 新建网关实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::Instance` 在 ROS 栈中创建并管理专享网关实例：需要新环境入口、独立规格或计费单元时创建；只是读取已有实例信息时不要创建资源，改用 `DATASOURCE::ApiGateway::Instance`（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）。本页按创建实例的决策顺序组织：先定安全策略、规格与可用区，再定计费与生命周期，最后核对输入绑定与返回值边界。创建之后哪些配置还能改、变更前如何核实，见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。属性完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)。

## 创建前必须确定的四件事

四个必填属性都要显式写入 `Properties`，缺一项模板即不合法；值通常 `Ref` 调用方提供的 String 参数（`<...>` 为占位符，实际模板使用用户指定的逻辑 ID）：

```json
"Properties": {
  "HttpsPolicy": { "Ref": "<HttpsPolicy参数>" },
  "InstanceName": { "Ref": "<InstanceName参数>" },
  "InstanceSpec": { "Ref": "<InstanceSpec参数>" },
  "ZoneId": { "Ref": "<ZoneId参数>" }
}
```

官方属性表里「必须」为是的顶层属性只有上述四项；`AutoPay`、`ChargeType`、`DeletionForce`、`Duration`、`PricingCycle`、`Tags` 都是可选属性（`PricingCycle` 在 `ChargeType` 为 `PrePaid` 时条件必填，见下文「计费与续费决策」），按业务需要与调用方要求取舍，不属于必填集合，也不必为「表里还有字段」而逐项补齐。

- **HTTPS 安全策略（`HttpsPolicy`）**：只接受 `HTTPS2_TLS1_0`、`HTTPS2_TLS1_2`、`HTTPS1_1_TLS1_0` 三个枚举，按客户端 TLS 兼容与合规要求选择；不要写 `TLS1.2` 这类口语化值或自造组合。
- **实例名称（`InstanceName`）**：字符串，长度 1~50 个字符，可包含汉字、英文字母、数字与特殊字符 `-`、`/`、`.`、`_`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）。命名先按该长度与字符集核对，再叠加调用方自己的命名规范，不臆造额外限制。
- **实例规格（`InstanceSpec`）**：官方示例 `api.s1.small`；规格决定容量与价格，完整规格清单与可售情况以官方文档为准，示例不是穷尽枚举，不要凭记忆补规格名。
- **可用区（`ZoneId`）**：官方示例 `cn-beijing-MAZ2(f,g)` 为多可用区写法。受支持可用区必须经 `DescribeZones` 查询；该接口的参数与 ROS 属性层级无对应关系，不得把 API 返回结构直接搬入模板。

## 计费与续费决策

- `ChargeType` 默认 `PostPaid`（按量付费），包年包月写 `PrePaid`，生成时统一用规范写法 `PrePaid` / `PostPaid`。schema `AllowedValues` 还接受别名 `PayAsYouGo`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`，取值以 schema `AllowedValues` 为准。
- `ChargeType` 官方描述文本提及 router interface，属文案复制残留，与本资源无关；有效值与默认值以 schema 枚举为准。
- 选包年包月 `PrePaid` 时 **`PricingCycle` 条件必填**，合法值以 `AllowedValues` 为准：`Month`（默认）、`Year`；官方描述文本中的小写 year/month 不是枚举值。按年意图必须显式写 `Year`，不能靠默认值表达。
- `Duration`（Number）与 `PricingCycle` 联动，分支范围与创建前核对顺序见下文「预付费周期—时长排查」。
- `AutoPay`（Boolean，可选，默认 `true`）：官方中文定义为“到期是否自动续费”，英文描述为续费自动支付；不需要自动续费时显式写 `false`。开启前账户需满足官方要求的支付前提，完整前提查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)，不要凭记忆补全余额等条件。

### 预付费周期—时长排查

[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)明确：`PricingCycle` 为 `Month` 时 `Duration` 取 1~9；为 `Year` 时取 1~3。4~9 只在按月分支合法，按年写 4~9 一律判为误配；选择按年付费却沿用按月时长范围，属于周期—时长误配。

创建前按以下顺序核对：

1. 确认 `ChargeType` 为 `PrePaid`：未写或为 `PostPaid` 时按量付费，不适用该周期—时长组合。草稿若用 schema 别名，先按上文「计费与续费决策」归一为 `PrePaid`/`PostPaid` 再判断；`Subscription` 等预付费别名同样进入本排查，不要因字面不是 `PrePaid` 而跳过周期—时长核对。
2. 确认 `PricingCycle` 已显式写入且取值为 `Month` 或 `Year`；`PrePaid` 时条件必填，缺失先判为配置不完整并补齐。官方给出的默认值 `Month` 不豁免该条件必填，也不要凭 `Duration` 数值反推周期。
3. 按上一步确定的周期分支核对 `Duration`：`Month` 用 1~9，`Year` 用 1~3，不要把按月范围套到按年分支。
4. 组合不落在对应分支内时判为配置误配，按调用方真实购买意图修正 `Duration` 或 `PricingCycle`；超范围先回查周期是否写错，不要放宽范围。

schema 给 `Duration` 的 `AllowedValues` 是平铺的 1~9，不表达周期联动；数值通过平铺枚举校验不代表在 `Year` 分支合法，仍须按上述条件约束单独核对。

周期与时长要在创建前定妥，不要留到栈更新时再改：官方属性表把 `Duration`、`PricingCycle` 标为不允许更新。完整创建/更新边界、「不允许更新」时的核实顺序见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)；创建后的计费变更途径查[产品指南](https://help.aliyun.com/zh/api-gateway/)，本页不推断。

## 创建输入与参数绑定排查

- **绑定归属**：四个必填属性各自 `Ref` 调用方为本资源该属性声明的参数；调用方明确指定某属性改绑其他输入时，按指定绑定逐项照写，未被要求删除的既有参数与字段原样保留，其余属性仍各自绑定对应参数。不要把数据源的 `InstanceId`、环境/交付开关或另一资源的输入当作创建属性值。是否创建由 `Condition` 表达，复用调用方已声明的条件，开关取值不进入业务属性。只读取已有实例时改用数据源，见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- **类型随属性**：`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId`、`ChargeType`、`PricingCycle` 为 String，`Duration` 为 Number，`Tags` 为 List（对象列表）。承载参数类型按所承载属性确定，不从其他参数复制；资源属性表里的“必填”只约束资源 `Properties`，不要转写成参数定义里的额外键。
- **参数键取舍**：调用方限定字段范围时，参数定义只写其明确要求的键；未被要求的键即使本身合法也不追加，包括模板级或参数级的 `Description` 等描述性元数据。资源 schema 的属性枚举（如 `HttpsPolicy` 三个值）是属性合法边界，不自动成为参数 `AllowedValues`；调用方明确给出取值限制或元数据时逐项照写，未指定时不自行追加 `AllowedValues`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata` 或参数分组。参数写法见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- **下游引用**：输出与下游资源取实例资源自身的返回属性（如 `InstanceId`），不能用输入参数替代返回值；`Fn::GetAtt` 第二元素必须在实例资源返回值列表内。

## 生命周期与标签

- `DeletionForce` 默认 `false`，仅当实例处于 `START_FAILED` 等异常状态、需要强制删除清理时才设 `true`；正常实例不要开启，删除失败排查时先核对该开关。
- `Tags` 创建时最多 20 个（`Length.Max=20`）；列表项为对象，完整路径 `Properties.Tags[i].Key`（必填，1~128 个字符）、`Properties.Tags[i].Value`（0~128 个字符）。键和值都不能以 `aliyun` 或 `acs:` 开头，也不能包含 `http://` 或 `https://`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）。创建前核对项数上限与键值字符限制，不要按 API/SDK 标签参数推断 ROS 层级。顶层 `Tags` 的栈更新边界与子属性更新标记见[迁移网关实例配置](knowledge://clouds/aliyun/products/apigateway/migrate-instance.md)。

## 返回值边界（Fn::GetAtt）

实例资源可输出：`Arn`、`EgressIpv6Enable`、`InstanceId`、`InstanceType`、`InternetEgressAddress`、`SupportIpv6`、`VpcEgressAddress`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。

- `InstanceId` 最常用，最短写法 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，可用于栈输出或作为数据源的查询条件；同栈创建后读取实例配置时，把数据源 `InstanceId` 指向该返回值，形成先创建后查询的隐式依赖（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）。
- `Arn` 只有实例资源返回，数据源没有。
- 实例资源不返回 `InstanceName`、`HttpsPolicy`、`ZoneId`、`InstanceSpec`、`AclId` 等；这些要么是写入的输入属性，要么经数据源读取。`InstanceType` 是只读输出属性，不能当输入写入。

## 易错边界

- 四项必填属性齐全；`InstanceName` 长度与字符集在官方约束内；`HttpsPolicy`、`ChargeType`、`PricingCycle` 取值在官方枚举或 `AllowedValues` 内；`PrePaid` 已显式配 `PricingCycle`，`Duration` 与周期组合合法（见上文「预付费周期—时长排查」）；`Tags` 不超过 20 项、每项含 `Key` 且键值符合字符限制。
- `Fn::GetAtt` 的第二元素必须属于实例资源的返回值列表；取 `AclId` 等数据源独有字段会失败，归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 仍需另查官方资料的部分：`AutoPay` 开启时的完整账户前提、实例规格与可用区的可售情况；查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)或 `GetResourceType`，不得虚构取值。
