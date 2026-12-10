# 创建与变配 Hologres 实例

何时采用：业务需要新的 Hologres 实例，或对模板内实例调整规格、存储与计费。资源类型为 `ALIYUN::Hologram::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)）。只是引用已有实例的信息时不要新建，改用[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

## 创建前必须定下的输入

五项必填属性都位于资源的 `Properties` 下（资源属性层，不是参数或输出）：`InstanceName`（实例名称）、`InstanceType`（实例形态）、`PaymentType`（计费方式）、`ZoneId`（可用区）、`Endpoints`（域名列表）。其余属性只在需求要求或条件必填时补充。

- `Endpoints` 是 list，可绑定 `Json` 类型参数；列表项内部结构未在离线摘要中给出（待核实），不得凭字段名推断嵌套字段。其余四项为 string，可绑定 `String` 参数。
- `ZoneId` 需与目标地域的实际可用区匹配；可用区库存、可售规格与账号权限不在模板离线校验范围内，创建结果以云端执行为准。
- `Follower` 形态依附主实例，涉及 `LeaderInstanceId`（主实例 ID）；两者的条件必填关系未被离线摘要确认（待核实），使用前核实，不要默认可选。

最短局部片段（尖括号为占位符，仅示意必填结构，非完整模板）：

```json
"Properties": {
  "InstanceName": { "Ref": "<实例名称参数名>" },
  "InstanceType": "Standard",
  "PaymentType": "Subscription",
  "ZoneId": { "Ref": "<可用区参数名>" },
  "Endpoints": { "Ref": "<Endpoints参数名>" }
}
```

## 实例形态怎么选（InstanceType）

官方 AllowedValues：`Standard`、`Follower`、`Warehouse`、`Shared`。

- `Standard`（通用型）：通用分析负载的常见选择。
- `Follower`（只读从实例）：需要只读扩展时采用，依赖主实例（见上）。
- `Warehouse`（计算组型）：具体能力与适用场景摘要未展开，选型前查官方产品文档，不要凭名称推断用法。
- `Shared`：官方描述在摘录中截断（待核实），不要凭名称推断其语义或计费形态。

## 计费方式与购买参数的联动（PaymentType）

`PaymentType` 的官方 AllowedValues 是两组计费别名，取值必须逐字匹配、区分大小写，不得自造枚举之外的变体：

- 后付费类：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`、`postPaid`
- 预付费类：`Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`、`prePaid`

常见选择思路：短期、弹性或验证性负载用后付费；长期稳定负载用预付费并锁定购买时长。计费方式决定以下参数是否生效：

- `StorageSize`（标准存储，GB）与 `ColdStorageSize`（低频存储，GB）：后付费实例忽略这两个参数，显式容量规划只对预付费生效；取值范围与步长摘要未给出，配置前查官方资源定义，不要凭常见示例推断最小值或步长。
- `Duration`（购买时长）：官方 AllowedValues 为 `1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 24, 36, 60`（官方示例以月计）；后付费无需指定。
- `PricingCycle`（计费周期）：AllowedValues 为 `Month`、`Hour`。摘录明确预付费仅支持 `Month`；后付费的周期限制描述被截断（待核实），完整条件以官方定义为准。
- `AutoPay`：默认 `true` 自动支付；`false` 仅生成订单不支付。完整适用条件在摘录中截断（待核实），选 `false` 前先确认后续支付流程，不要假设订单已支付。

最短局部片段（预付费组合的常见示例，非完整模板）：

```json
"PaymentType": "Subscription",
"PricingCycle": "Month",
"Duration": 2
```

## 规格、存储与扩展能力

- `Cpu`：计算规格。常见示例：8 核 32 GB（计算节点数 1）、16 核 64 GB（计算节点数 1）；更大规格的描述在摘录中被截断。这些只是常见示例，不是完整枚举或校验白名单，完整规格列表与计算节点对应关系查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)。
- `GatewayCount`：网关节点数量，按需声明；未指定时的默认行为摘要未说明。
- `InitialDatabases`：初始化数据库，多个数据库名用英文逗号 `,` 分隔；不需要初始化时不写。
- `ResourceGroupId`（资源组）、`ProductCode`（产品代码）：按需声明；`ProductCode` 的语义与取值摘要未展开，不要自行编造取值。
- `Tags`：实例标签，最多 20 项（`Length.Max = 20`）；列表项内部结构未被摘要覆盖（待核实），不得凭字段名推断嵌套层级。

## 变配（ScaleType）

AllowedValues：`UPGRADE`（升配）、`DOWNGRADE`（降配）。官方提示升配目标规格不能低于原规格，但该描述在摘录中截断（待核实）；完整变配约束与栈更新行为（原地变配或替换）以官方定义为准。变配面向已有实例的更新，同时受计费方式与规格列表约束：先核实 `Cpu` 目标规格再声明，可先经[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)读取当前规格再定目标。

## 输出与下游引用

`Fn::GetAtt` 合法输出属性（官方摘要）：`AutoRenewal`、`ColdStorageSize`、`CommodityCode`、`ComputeNodeCount`、`Cpu`、`CreateTime`、`EnableHiveAccess`、`Endpoints`、`ExpirationTime`、`GatewayCount`、`GatewayCpu`、`GatewayMemory`、`InstanceId`、`InstanceName`、`InstanceOwner`、`InstanceType`、`Memory`、`PaymentType`、`ResourceGroupId`、`StorageSize`、`SuspendReason`、`Tags`、`Version`、`ZoneId`。

- 下游取实例 ID 用 `Fn::GetAtt` 的 `InstanceId`；对该资源使用 `Ref` 的返回值离线摘要未说明（待核实）。
- 创建后可用 `ComputeNodeCount`、`GatewayCpu`、`GatewayMemory` 等输出核对实际交付的规格。
- 同栈的数据源查询本资源时，`InstanceId` 接本资源的 `Fn::GetAtt` 输出，见[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。

## 易错边界

- 先定计费方式再补配套参数：把预付费经验套用到后付费（或反之）是最常见的配置错误来源。
- 不要把 `Cpu` 常见示例、截断的 `Shared` 描述或截断的变配约束当作完整规则。
- 资源字段可能随 schema 版本变化，未覆盖字段使用前查询目标官方 schema，核实入口见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
