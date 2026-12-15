# 创建与变配 Hologres 实例

何时采用：业务需要新的 Hologres 实例，或对模板内实例调整规格、存储与计费。资源类型为 `ALIYUN::Hologram::Instance`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)）。只是引用已有实例的信息时不要新建，改用[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)。返回产品入口：[实时数仓 Hologres](knowledge://clouds/aliyun/products/hologram/hologram.md)。

## 创建前必须定下的输入

五项必填属性都在资源 `Properties` 下（属性层，不是参数或输出）：`InstanceName`（实例名称）、`InstanceType`（实例形态）、`PaymentType`（计费方式）、`ZoneId`（可用区）、`Endpoints`（域名列表）。其余属性只在需求要求或条件必填时补充。

- `Endpoints` 是 list，绑 `Json` 参数；列表项内部结构摘要未给出（待核实），不得凭字段名推断嵌套字段。其余四项 string，绑 `String` 参数。
- `ZoneId` 需与目标地域的实际可用区匹配；库存、可售规格与账号权限以云端执行为准。
- `Follower` 形态依附主实例，涉及 `LeaderInstanceId`（主实例 ID）；两者的条件必填关系摘要未确认（待核实），使用前核实，勿默认可选。

绑定示意（尖括号占位，非完整模板）：`"InstanceName": { "Ref": "<参数名>" }`，其余属性同理，可写字面值。

## 实例形态怎么选（InstanceType）

官方 AllowedValues：`Standard`、`Follower`、`Warehouse`、`Shared`。

- `Standard`（通用型）：通用分析负载的常见选择。
- `Follower`（只读从实例）：需要只读扩展时采用，依赖主实例（见上）。
- `Warehouse`（计算组型）：能力与适用场景摘要未展开，选型前查官方产品文档，勿凭名称推断。
- `Shared`：官方资源文档明确该形态无需指定 `Cpu` 规格，`PricingCycle` 默认 `Hour`；完整能力语义摘录未展开（待核实），勿凭名称推断用途或计费形态。

## 计费方式与购买参数的联动（PaymentType）

`PaymentType` 的官方 AllowedValues 是两组计费别名，取值必须逐字匹配、区分大小写，不得自造枚举之外的变体：

- 后付费类：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`POSTPAY`、`postPaid`
- 预付费类：`Subscription`、`PrePaid`、`PrePay`、`Prepaid`、`PREPAY`、`prePaid`

选择：短期、弹性或验证性负载用后付费；长期稳定负载用预付费并锁定时长。计费方式决定以下参数是否生效：

- `StorageSize`（标准存储，GB）与 `ColdStorageSize`（低频存储，GB）：后付费实例忽略这两个参数，显式容量规划只对预付费生效；取值范围与步长摘要未给出，配置前查官方资源定义，勿凭示例推断最小值或步长。
- `Duration`（购买时长）：官方 AllowedValues 为 `1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 24, 36, 60`（官方示例以月计）；后付费无需指定。
- `PricingCycle`（计费周期）：AllowedValues 为 `Month`、`Hour`。[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)明确预付费（PrePaid）仅支持 `Month`，后付费（PostPaid）仅支持 `Hour`，`Shared` 形态默认 `Hour`；周期与计费方式不匹配属于配置错误。该属性不允许更新。
- `AutoPay`：默认 `true` 自动支付；`false` 仅生成订单不支付，选它前先确认后续支付流程，不要假设订单已支付。完整适用条件摘录截断（待核实）。

## 规格、存储与扩展能力

- `Cpu`：计算规格，填写核数即可，允许更新。官方常见规格与计算节点对应：8 核 32 GB（节点 1）、16 核 64 GB（节点 1）、32 核 128 GB（节点 2）、64 核 256 GB（节点 4）、96 核 384 GB（节点 6）、128 核 512 GB（节点 8）。以上是常见示例而非完整枚举或白名单：8 核 32 GB 仅限体验、不可用于生产；`Shared` 形态无需指定规格；购买 1024 核以上规格需提交工单申请。更大可售规格与节点对应查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)。
- `GatewayCount`：网关节点数量，按需声明；未指定时的默认行为摘要未说明。
- `InitialDatabases`：初始化数据库，多个数据库名用英文逗号 `,` 分隔。
- `ResourceGroupId`（资源组）：按需声明；为空时使用账号默认资源组（官方正文），不需要显式指定默认资源组。
- `ProductCode`（产品代码，string，不允许更新）：标识站点与售卖形态，须与站点、`PaymentType` 一致，不要自造取值。官方正文取值——中国站：`hologram_maxcomputeAccelerate_public_cn`（湖仓加速）、`hologram_combo_public_cn`（预付费包年包月）、`hologram_storage_dp_cn`（存储抵扣包）、`hologram_postpay_public_cn`（后付费按量付费）、`hologram_cu_dp_cn`（计算抵扣包）；国际站：`hologram_prepay_public_intl`（预付费包年包月）、`hologram_postpay_public_intl`（后付费按量付费）、`hologram_maxcomputeAccelerate_public_intl`（湖仓加速）。可能新增的取值查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)。它是业务属性而非开关：须绑定承载产品代码取值的字符串参数，不要把启停/交付等控制开关 `Ref` 到该属性；业务启停走 `Conditions`。
- `Tags`：实例标签，最多 20 项（`Length.Max = 20`）；列表项内部结构未被摘要覆盖（待核实），不得凭字段名推断嵌套层级。

## 变配写法排查（ScaleType）

规划调整已有实例的计算规格或存储时，先核对目标数值与变配方向。`ScaleType` 取 `UPGRADE`（升配）或 `DOWNGRADE`（降配），该属性不允许原地更新。方向规则见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)：

- **升配 `UPGRADE`**：各规格字段不能小于原规格；为空的字段表示维持原规格不变；在此基础上至少一项规格比原规格大。
- **降配 `DOWNGRADE`**：各规格字段不能大于原规格；为空的字段表示维持原规格不变；在此基础上至少一项规格比原规格小。
- **空字段一律维持原规格**（不是 0，也不是取消该配置），维持原值不计入“至少一项变化”。
- **同一次变配只能一个方向**：升配不允许任何一项变小，降配不允许任何一项变大。

参与比较的常见规格字段为 `Cpu`、`StorageSize`、`ColdStorageSize`，三者均允许更新；后付费实例忽略 `StorageSize`/`ColdStorageSize`（见上文计费联动），把存储变化当作唯一变化项时先确认计费方式，变化须落在 `Cpu` 等生效字段上。`ZoneId`、`ProductCode`、`PricingCycle`、`Duration`、`ScaleType` 官方属性表标注不允许更新，修改这些属性须另行核对支持的变更方式。计入“规格”比较的字段范围以官方资源定义为准。

### 三类常见写法逐一判定

先确认实例的当前规格。同栈实例可从创建资源的 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出核对。对外部实例或可能已在栈外变配的实例，按[复用专题的迁移前核对顺序](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)查询当前值。用当前值判断计划是否符合变配方向：

1. **方向与数值矛盾**（如 `DOWNGRADE` 时调大 `Cpu`）：先确认业务需要升配还是降配。修订尚未部署的草稿时，选择相符的方向和规格。对已部署实例，若方案需要改变原来的 `ScaleType`，按下文核对变更方式。
2. **所有规格字段留空或全部等于原值**：没有严格变化项，达不到变配条件。确需变配时至少修改一项在当前计费方式下生效的规格。无需变配时，不为此发起更新。
3. **同一次变配混合调大与调小不同项**（如 `Cpu` 调大同时 `StorageSize` 调小）：每次计划只保留同方向的变化，其余规格维持原值。后续反向调整前重新核对实际规格与支持的变更方式。

更新已部署实例前，对照已部署模板与参数确认 `ScaleType` 是否会新增、移除或改变取值，并[用更改集预览](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)检查目标资源是否会被替换或移除。需要改变 `ScaleType`、预览出现替换或无法确认原地变配时，先核实产品支持的变配方式和对现有实例的影响，再决定如何处理。预览与离线校验均无法确认更新最终成功。

## 属性绑定与输入参数

参数 `Type` 映射、必填由不写 `Default` 表达（`Required` 不参与校验）、`AllowedValues` 只承载需求明确列出的取值、命名规则覆盖范围与复核顺序，两类资源通用，统一见[模板参数绑定与命名](knowledge://clouds/aliyun/products/hologram/template-parameters.md)，此处不重复。创建资源注意：`Cpu` 常见档位与 `ProductCode` 取值都是开放集合（见上），不要复制成参数层封闭白名单；`ProductCode` 须绑定承载其取值的字符串参数，不要误绑控制开关。

## 输出与下游引用

`Fn::GetAtt` 合法输出属性（官方摘要）：`AutoRenewal`、`ColdStorageSize`、`CommodityCode`、`ComputeNodeCount`、`Cpu`、`CreateTime`、`EnableHiveAccess`、`Endpoints`、`ExpirationTime`、`GatewayCount`、`GatewayCpu`、`GatewayMemory`、`InstanceId`、`InstanceName`、`InstanceOwner`、`InstanceType`、`Memory`、`PaymentType`、`ResourceGroupId`、`StorageSize`、`SuspendReason`、`Tags`、`Version`、`ZoneId`。

- 下游取实例 ID 用 `Fn::GetAtt` 的 `InstanceId`；`Ref` 的返回值离线摘要未说明（待核实）。创建后可用 `ComputeNodeCount`、`GatewayCpu`、`GatewayMemory` 等输出核对实际交付规格，变配前用 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出取原规格。
- 同栈数据源查询本资源时，`InstanceId` 接本资源的 `Fn::GetAtt` 输出（见复用专题）。

## 易错边界

- `Cpu` 常见示例与截断的 `Shared` 语义都不是完整规则；未覆盖字段与 schema 版本差异使用前查官方定义，核实入口见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
