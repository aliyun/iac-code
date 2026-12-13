# 条件切换付费类型时的计费参数排查（ALIYUN::MarketPlace::Order）

返回产品入口：[云市场（Alibaba Cloud Marketplace）ROS 资源参考](knowledge://clouds/aliyun/products/marketplace/marketplace.md)。适用于按环境条件或参数在 `Prepaid`（包周期订阅）与 `Postpaid`（按量）间切换 `ChargeType`、`Duration`/`PricingCycle` 由同一组参数供给的下单模板，以及“时长不生效”“订阅变一次性购买”“周期与费用不符”类排查。Condition 写法见主入口与 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，本页不重复示例。

依据：[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order)与 ROS `GetResourceType` 摘要；口径不一致在下文标注，未覆盖的组合以官方 schema 与商品页为准。

## 何时用本页

- 同一模板用参数或条件切换付费类型（如生产包周期、测试后付费），要确认每个分支实际买到了什么。
- 结果与预期不符：以为买了固定时长却按量计费；预期订阅却只购买一次；周期长于预期导致多付。
- 出现输入参数或输出引用类问题：核对参数定义（必填、类型、取值约束）、命名、`Ref` 绑定与下游输出。

## 各付费类型下生效与被忽略参数对照

| 属性 | `ChargeType=Prepaid` | `ChargeType=Postpaid` |
| --- | --- | --- |
| `Duration` | 生效；官方正文可选值 1、2、3、6、12、24（单位：月），默认 1，与 `PricingCycle` 联合使用 | 被忽略（不生效、不报错；摘要明示） |
| `PricingCycle` | 仅可取 `Month` 或 `Year`；无默认值；未指定表示只购买该资源一次 | 被忽略（不生效、不报错；正文明示） |
| `Quantity` | 生效，购买数量，默认 1 | 同左 |
| `ProductCode` / `SkuCode` / `Preference` | 生效（前两者必填；`Preference` 键结构查官方 schema） | 同左 |

- `Prepaid` 未指定 `PricingCycle` 即只购买一次，单留 `Duration` 不构成订阅周期；`PricingCycle` 无默认值，不得默认为 `Month`。
- 官方正文的可购周期为一个月、一个季度、半年、一年、两年，由 `Duration`（月数）与 `PricingCycle`（单位）联合表达；合法组合未逐项列出，需要精确组合时查官方文档与商品页，不臆测映射或组合白名单。
- 统一使用规范拼写 `Prepaid`/`Postpaid`；官方“忽略”规则原文仅针对 `Postpaid` 拼写，其他拼写变体见下文口径复核，不做无证据推广。

## 两类典型错误配置：定位与修正

### 一、切到 Postpaid 后仍保留时长参数并误以为生效

- **现象与风险**：切到 `Postpaid` 后模板仍随公共 Properties 保留 `Duration`/`PricingCycle`。结构合法、部署不报错，但两属性被静默忽略、不产生时长承诺；据此估算费用或续购周期会误判，进而重复下单补购、多付。
- **定位**：先确认 `ChargeType` 的 `Ref` 指向付费类型参数而非是否下单的环境/交付开关（误绑会传入开关取值，导致取值非法或分支失真）；再逐分支确认条件表达式或参数实参（含默认值）选中的付费类型，检查 `Duration`/`PricingCycle` 是固定值还是参数引用、是否仍被写入并被当作生效配置。
- **修正**：`Postpaid` 分支移除这两个属性（共用 `Properties` 时按下节写法真正删除），不依赖它们表达周期或费用。业务需要固定时长就把该分支显式置为 `Prepaid` 并按下条配齐周期参数，不要为“兼容”保留并依赖它们推算周期或费用。

### 二、Prepaid 漏配 PricingCycle，把包周期订阅误当一次性购买

- **现象与后果**：期望按月/按年订阅却只写 `ChargeType: Prepaid` 与 `Duration`，漏配 `PricingCycle`；它无默认值、不会自动补成 `Month`，官方规则是“不指定 `PricingCycle` 则表示只购买该资源一次”——订阅落空、周期漏购，事后补购多付。反向错配（一次性购买却配上 `PricingCycle` 与较长 `Duration`，或周期/时长配错放大）会买入长于预期的周期。
- **定位**：核对 `Prepaid` 分支是否同时显式声明 `PricingCycle`（仅 `Month`/`Year`）与 `Duration`（正文可选周期值）；若为 `Ref`，确认调用方实际传值且参数允许该取值，不靠默认值兜底。
- **修正**：订阅场景显式写入 `PricingCycle` 与 `Duration` 组合表达预期周期；一次性购买则明确不写 `PricingCycle` 并确认是业务意图。最短片段（非完整模板，示意购买一个月）：

```json
"ChargeType": "Prepaid",
"PricingCycle": "Month",
"Duration": 1
```

条件切换模板中，两个分支各自的参数生效性按上表核对，并确认订单资源与引用它的输出使用同一 Condition，一致创建或跳过（见[产品入口](knowledge://clouds/aliyun/products/marketplace/marketplace.md)）。

## 让分支真正不带被忽略属性（Fn::If + ALIYUN::NoValue）

共用一份 `Properties` 时，仅“知道被忽略”不足以消除误读。官方明确 `Fn::If` 可用于 `Resources` 与 `Outputs` 的属性值，并可用返回值 `ALIYUN::NoValue` 删除该属性（[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)、[伪参数](https://help.aliyun.com/zh/ros/user-guide/pseudo-parameters)）：把可选计费属性写成条件表达式，`Postpaid` 分支返回 `{"Ref": "ALIYUN::NoValue"}`，建栈或更新时该属性被删除，而不是留一个不生效的值。最短片段（仅包周期分支带周期单位）：

```json
"PricingCycle": {"Fn::If": ["<包周期条件>", {"Ref": "<周期参数>"}, {"Ref": "ALIYUN::NoValue"}]}
```

- **必选属性陷阱**：`ALIYUN::NoValue` 用在必选属性上不会删除它，而是按类型取默认值（String 为空字符串、Number 为 0、数组为空数组）。`ProductCode`/`SkuCode` 必填，不能用它“留空”，否则会把空串当商品编码下单。
- `Duration`/`PricingCycle` 都是可选属性，可安全删除；但 `Prepaid` 分支删掉 `PricingCycle` 就回到“只购买一次”的语义，用它表达一次性购买须确认是业务意图，不能用它掩盖漏配。
- 该写法只决定属性是否下发，不改变计费规则；生效与被忽略仍以上表为准。

## 默认值与取值口径差异复核

- **`ChargeType` 默认值**：官方正文写 `Postpaid（默认值）`，GetResourceType 摘要写 `Default value is Prepaid`，两源冲突且直接决定是否计费订阅。不依赖任何一侧默认值：显式声明 `ChargeType`（条件切换时保证每分支取值确定），部署前用 ROS `GetResourceType` 复核，以当前官方 schema 为准。
- **`Duration` 取值口径**：官方正文枚举 1、2、3、6、12、24（月，默认 1），摘要的结构校验为 Range 1–100，更宽。范围内的数（如 5）可能通过校验却不对应可购周期；业务取值优先按正文周期说明与商品页，超出正文可选值先查官方 schema，最终校验以当前 schema 为准。
- **取值拼写**：正文规范拼写为 `Prepaid`/`Postpaid`；摘要 AllowedValues 另接受变体（区分大小写，按原文用）：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。新模板用规范拼写；变体是否触发同样的忽略/周期规则未经证实，以官方定义为准。

## 输入绑定与输出核对

- 出现输入参数问题时，逐个属性核对 `Ref` 指向语义一致的参数：`ChargeType` 引用付费类型参数，`Duration`/`PricingCycle`/`Quantity` 各自引用对应的时长、周期、数量参数；不要把其他业务开关（如交付/部署开关）或其他资源的输入误绑到计费属性上。切换分支时同步核对各属性引用是否仍与当前付费类型匹配。
- **调用方明确绑定优先（先识别逻辑 ID）**：“<业务名称>对应（或使用/为）<产品>产品的<资源短名>，由栈负责新建或配置”这类句子即逻辑 ID 的明确绑定，不只是产品映射：“对应”前的业务名原样写入 `Resources`，即使它同时是流程/流水线/环节名；其后的短名只用于确定 ROS 类型（`Order` → `ALIYUN::MarketPlace::Order`）。存在绑定句时逻辑 ID 已确定，别处不再出现该名称也不成立“未指定逻辑 ID”，不得回退为类型短名、按“产品名+短名”猜名，或因知识库示例另有有效写法而改名；仅当完全没有命名或绑定表述时才自拟并全篇一致。输出要求说的是返回属性含义（“订单 ID”即 `OrderId`），不是逻辑 ID，`Fn::GetAtt` 的资源名仍用该业务名。
- **逻辑 ID 决定三处命名与引用**：`Resources` 键、按逻辑 ID 与属性原名直接拼接的参数前缀、`Fn::GetAtt` 第一操作数须同名，出现类型短名即误绑。命名按调用方约定逐字执行，不加减分隔符、不改前缀与大小写，未单独指定的属性同样按该约定生成。若命名、输出引用与资源键同时疑似不符约定，先查逻辑 ID 是否识别错；修正后逐项回读全部 `Ref`/`Fn::GetAtt`，确认指向实际声明的参数名与逻辑 ID，避免输出指向旧 ID 或未声明资源。
- **必填语义与参数元数据**：必填性由“不提供 `Default`”表达——建栈时未传值且无默认值即报错；`Required` 合法但[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)明确它“仅在前端体现效果，并不影响参数的验证”，不能把带默认值的参数变成必填。调用方限定“仅使用要求的字段”即字段白名单：`Description`、`Required`、`Label`、`AssociationProperty`/`AssociationPropertyMetadata` 等未要求的元数据一律不补写，合法或看似无害也不例外；`Outputs` 同样只留要求的字段（如 `Value` 与要求的 `Condition`）。
- **参数类型与约束映射**：参数类型按资源定义映射——`ProductCode`/`SkuCode`/`ChargeType`/`PricingCycle` 用 String，整数 `Duration`/`Quantity` 用 Number，map 型 `Preference` 用 Json；调用方限定取值时用 `AllowedValues`，敏感 Json 参数按要求配 `NoEcho`；不用输入参数替代资源返回值。
- 出现类型或输出错误时，区分创建与只读查询：`ALIYUN::MarketPlace::Order` 是下单（创建）资源，官方可用返回属性仅 `OrderId`；不要引用只读查询类资源的返回属性或不存在的属性。资源类型未解析时按官方定义填 `ALIYUN::MarketPlace::Order`，不要以查询类资源替代下单。

## 排查顺序小结

1. 确认 `ChargeType` 的 `Ref` 绑定指向付费类型参数，解析值（含参数实参与默认值）落在预期分支。
2. 确认逻辑 ID 按绑定句识别（业务名而非类型短名），再核对参数定义与命名：必填输入不写 `Default`，只留要求的元数据；资源键、参数名前缀与输出引用同名。
3. 按上表核对当前付费类型下生效与被忽略的参数，删除被忽略却被依赖的属性；`Prepaid` 分支确认 `PricingCycle` 与 `Duration` 同时显式生效。
4. 条件切换时确认订单资源与相关输出使用同一 Condition。
5. 周期组合、拼写变体或默认值存疑时，查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order)或 ROS `GetResourceType`（`ResourceType: ALIYUN::MarketPlace::Order`），不臆测。
6. 费用与周期预期只按实际生效参数重估；离线校验不能验证实际扣费与订单结果。

完整属性定义、枚举别名与示例以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)为准。
