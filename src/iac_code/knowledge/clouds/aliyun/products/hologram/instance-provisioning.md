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

通过栈更新调整已有实例的计算规格或存储时使用。`ScaleType` 声明变配方向，AllowedValues：`UPGRADE`（升配）、`DOWNGRADE`（降配）。方向规则来自[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-hologram-instance)正文（已核实）：

- **升配 `UPGRADE`**：各规格字段不能小于原规格；为空的字段表示维持原规格不变；在此基础上至少一项规格比原规格大。
- **降配 `DOWNGRADE`**：各规格字段不能大于原规格；为空的字段表示维持原规格不变；在此基础上至少一项规格比原规格小。
- **空字段一律维持原规格**（不是 0，也不是取消该配置），维持原值不计入“至少一项变化”。
- **同一次变配只能一个方向**：升配不允许任何一项变小，降配不允许任何一项变大。

参与比较的常见规格字段为 `Cpu`、`StorageSize`、`ColdStorageSize`，三者均允许更新；后付费实例忽略 `StorageSize`/`ColdStorageSize`（见上文计费联动），把存储变化当作唯一变化项时先确认计费方式，变化须落在 `Cpu` 等生效字段上。`ZoneId`、`ProductCode`、`PricingCycle`、`Duration`、`ScaleType` 官方属性表标注不允许更新，不要借变配改可用区、计费代码或计费周期；更新标注不等于变配方向规则。计入“规格”比较的字段范围以官方资源定义为准。

### 三类常见写法逐一判定

只对照官方约束判定，不承诺具体报错文案或云端执行结果：

1. **方向与数值矛盾**（如声明 `DOWNGRADE` 却把 `Cpu` 写得比原值大）：不满足。修正：先澄清意图使方向与数值一致——确需调大改 `ScaleType` 为 `UPGRADE` 并满足升配规则；确需降配把各字段改到不大于原值且至少一项严格变小。不要靠删字段掩盖矛盾。
2. **所有规格字段留空或全部等于原值**：不满足，没有一项严格变化，两个方向都不成立。修正：在所声明方向上至少把一个规格字段写成严格变大/变小的目标值，其余留空维持原值；本就不需要变配时不要声明 `ScaleType`。
3. **同一次变配混合调大与调小不同项**（如 `Cpu` 调大同时 `StorageSize` 调小）：不满足，两个方向无法同时成立。修正：拆成两次栈更新，每次只含同方向变化；或本次只保留同方向变化项，其余留空维持原值。

排查顺序：先取原规格（本栈创建的实例直接读创建资源的 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出；外部实例经[复用与查询已有 Hologres 实例](knowledge://clouds/aliyun/products/hologram/instance-reuse.md)读取）→ 定方向 → 逐字段核对方向与“至少一项严格变化”，空字段按维持原值理解。“与原规格比较”依赖实例当前状态，不在模板离线校验范围内；原地变配还是替换待核实，以官方定义与云端执行为准。

## 属性绑定与输入参数

- 参数 `Type` 按属性类型映射，官方只支持 `String`、`Number`、`CommaDelimitedList`、`Json`、`Boolean`（[官方模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：文本用 `String`，整数（`Cpu`、`StorageSize`、`ColdStorageSize`、`Duration`、`GatewayCount`）用 `Number`，布尔（`AutoPay`）用 `Boolean`，列表（`Endpoints`、`Tags`）用 `Json`。不要自造类型名、把列表塞进字符串或把整数写成文本。
- “无默认值的必填参数”只由不写 `Default` 表达，与 `Required` 无关：官方称 `Required` 只影响控制台前端展示、不影响校验，未传值且无默认值时 ROS 始终按必填处理；保留 `Default` 再写 `Required: true` 不构成必填。需求未逐项指定参数元数据时，不给任何参数（含必填参数）写 `Required`；称参数“必填”不是补写 `Required: true` 的依据。
- 绑定按语义一一对应：每个属性引用承载其取值的参数，不要把启停等控制开关误绑为业务属性值（如 `ProductCode`，见上）。
- `AllowedValues` 只承载需求逐项明确列出的取值集合；泛称“按指定取值限制用 AllowedValues”而未列出具体值，不构成此要求。schema 自带封闭枚举（见上文）由 ROS 在资源属性层校验，需求未要求时不复制成参数白名单，也不追加其他元数据；本页枚举仅供选值核对。`ProductCode` 取值可能新增（见上）；`Cpu` 常见档位是开放示例（1024 核以上可经工单开通），写成封闭白名单会收窄可接受取值。
- 命名规则覆盖所有未显式给出参数名的参数：调用方按属性名列出要传递的属性（含可选属性）是在指定属性而非参数名，对应参数同样按统一命名规则命名；仅显式写出的参数名例外，可选属性不得退回裸属性名。
- 复核顺序：先核对调用方明确指定的绑定与引用目标；再按命名规则逐个核对全部参数名、各属性 `Ref` 目标与参数类型；最后核对下游引用（返回属性用 `Fn::GetAtt`，不用输入参数替代）与是否误用另一资源的输入（`InstanceId`、`RefreshOptions` 只属于查询资源）。

## 输出与下游引用

`Fn::GetAtt` 合法输出属性（官方摘要）：`AutoRenewal`、`ColdStorageSize`、`CommodityCode`、`ComputeNodeCount`、`Cpu`、`CreateTime`、`EnableHiveAccess`、`Endpoints`、`ExpirationTime`、`GatewayCount`、`GatewayCpu`、`GatewayMemory`、`InstanceId`、`InstanceName`、`InstanceOwner`、`InstanceType`、`Memory`、`PaymentType`、`ResourceGroupId`、`StorageSize`、`SuspendReason`、`Tags`、`Version`、`ZoneId`。

- 下游取实例 ID 用 `Fn::GetAtt` 的 `InstanceId`；`Ref` 的返回值离线摘要未说明（待核实）。创建后可用 `ComputeNodeCount`、`GatewayCpu`、`GatewayMemory` 等输出核对实际交付规格，变配前用 `Cpu`、`StorageSize`、`ColdStorageSize` 等输出取原规格。
- 同栈数据源查询本资源时，`InstanceId` 接本资源的 `Fn::GetAtt` 输出（见复用专题）。

## 易错边界

- `Cpu` 常见示例与截断的 `Shared` 语义都不是完整规则；未覆盖字段与 schema 版本差异使用前查官方定义，核实入口见[核实 Hologres 资源字段与模板校验](knowledge://clouds/aliyun/products/hologram/schema-verification.md)。
