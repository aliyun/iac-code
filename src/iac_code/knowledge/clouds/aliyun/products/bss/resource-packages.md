# 资源包选购与 ROS 订购

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

资源包（抵扣包）是预付费商品，先买额度、后抵用量；是否下单须对比资源包价格与预计按量费用，不能只因“名义上更优惠”而购买。`ALIYUN::BSS::ResourcePackage` 只订购资源包，不创建 ECS、RDS 等业务实例，抵扣范围以所购商品定义为准。购买、续费、预警、有效期与退订等管理操作见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。

- **复用已有资源包**：账号已有目标产品可用资源包时，先核对抵扣范围、剩余额度与有效期再复用，不在栈中重复购买。
- **同栈订购**：确需新购时在栈中声明 `ALIYUN::BSS::ResourcePackage`。创建即产生真实购买订单，部署前先完成抵扣匹配与生效时机判定；实际扣费与生效以订单和账单为准。退订与退费按资源包管理规则处理，删栈或删除该资源都不要假设自动退款。
- 判断优惠券抵扣或预算走[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)，不要用订购动作代替查询；订单已在别处创建、只需等待支付时改用 `ALIYUN::BSS::WaitOrder`，见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 选购前：先判定能否真正抵扣

下单前不要只看产品名称、规格和价格，先完成“账单费用 → 资源包抵扣范围”的逐项核对；任一维度不匹配就暂停下单，另选匹配商品或继续按量付费：

1. **定位费用来源**：在费用与成本控制台账单详情查看过去 3-6 个月或更长时间，确认按量费用主要来自哪些计费项，记录用量、地域与产品/实例类型。来源不清先补齐账单查询，不凭资源名称或使用习惯推断。
2. **核对抵扣范围**：将账单中的计费项、地域、产品/实例类型与目标资源包适用范围逐项比对。官方要求三者匹配否则无法抵扣，且不支持跨区域或跨产品转移；不要把“同属一个云产品”或“规格更大”当作匹配依据。
3. **确认额度与有效期**：按账单与历史趋势估算未来用量并预留超额保护。同类型资源包可叠加购买，按到期时间顺序管理，临近到期的优先抵扣。额度按周期刷新、希望每周期稳定抵扣的通常选周期用量型（按小时/按天/按月）；更关注一段有效期内累计抵扣的通常选总量型。
4. **选择生效时机**：
   - **立即生效**：不指定 `EffectiveDate` 即立即生效，适合当前已在消耗、希望尽快开始抵扣的用量。
   - **定时生效**：指定未来的 ISO 8601 UTC 日期，适合未来才开始消耗的用量；生效前产生的按量费用不在抵扣范围内。

抵扣规则与账单分析来源为[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)；`EffectiveDate` 的格式、立即/定时语义与不允许更新见[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)。

### 三种费用后果

- **错配**：地域、产品/实例类型或计费项不匹配时额度不能抵扣目标费用，原费用继续按量计费；不支持跨区域、跨产品转移。
- **超额**：额度用尽后对应云产品或计费项自动转按量计费，超出部分不被抵扣；可设置余量预警避免意外成本。
- **过期**：到期后同样自动转按量计费；超过有效期的额度作废，不能继续使用也不退款。

## 依赖与约束

资源包商品由 `ProductCode` + `PackageType` + `Specification` + `Duration` 组合定义，四者均必填，取值须构成目标产品实际在售的有效组合，并与商品查询接口返回一致：

- `ProductCode` 取 [QueryProductList](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-queryproductlist) 返回的 `ProductType`。
- `PackageType` 取 [DescribeResourcePackageProduct](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-describeresourcepackageproduct) 返回 `ResourcePackage` 对象的 `Code`。
- 该接口按 `ProductCode` 列出全部资源包类型：先按 `Code` 定位目标类型，再取该类型下 `Specification` 的 `Value` 与 `AvailableDuration` 的 `Value` 集合作为 `Specification`、`Duration` 取值，不要跨类型拼凑；`Duration` 单位与 `PricingCycle` 配套。

两接口属 `BssOpenApi` `2017-12-14`，优惠券接口属 `2023-09-30`，按接口选版本。它们只核对组合存在性与合法取值，不保证当前可购；库存、价格与权限须另行确认。

属性直接位于 `Properties` 下，无嵌套配置对象或列表项；不要按 BSS OpenAPI/SDK 参数名或其他产品资源包示例推断本类型的层级与命名。

- 必填：`ProductCode`、`PackageType`、`Specification`（String）与 `Duration`（Integer，模板参数用 `Number` 类型承接，不要用 String 参数替代）。
- `PricingCycle`：可选，`AllowedValues: ["Month", "Year"]`，默认 `Month`。用户明确选择月付或年付时，即使等于默认值也要显式写入；`Duration` 的单位必须与它配套。
- `AutoRenew`：Boolean，默认 `false`（不自动续费）；模板参数用 `Boolean` 类型承接，不要用 String 参数替代。
- `AutoRenewPeriod` 与 `AutoRenewPeriodUnit` 官方标为可选、允许更新，未规定与 `AutoRenew` 的条件必填关系；二者不触发续费，`AutoRenew` 为 `false` 时填写也不开启续费，填写须成对核对。`AutoRenewPeriodUnit` 取 `Month`/`Year`，默认 `Month`；`AutoRenewPeriod` schema 整体 `AllowedValues: [1, 2, 3, 6]`，中文属性表写“单位：月”，英文定义按 `AutoRenewPeriodUnit` 分单位（`Year` 取 1、2、3，`Month` 摘录截断），口径不一致，`Month` 完整取值与默认值未证实，以[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)为准（亦可查 [ROS CDK ResourcePackageProps](https://cdk.alibabacloud.com/csharp/ROS-CDK-bss/Structs/ResourcePackageProps/)），不要把整体 `AllowedValues` 当作任意单位白名单。
- 更新边界：`ProductCode`、`PackageType`、`Specification`、`Duration`、`PricingCycle`、`EffectiveDate` 不允许更新，创建后不能原地改购买组合或生效计划；`AutoRenew`、`AutoRenewPeriod`、`AutoRenewPeriodUnit` 允许更新。
- `EffectiveDate`：可选，ISO 8601 UTC 格式 `yyyy-MM-ddTHH:mm:ssZ`；立即/定时选择与生效前费用后果见“选购前”。
- 其他部署模式的条件必选项依据官方资源定义逐项核对；本页约束仅适用于 `ALIYUN::BSS::ResourcePackage`。

本页 schema 事实可直接用于绑定与自查；缺项、冲突或需完整枚举再查官方定义。文档临时不可达不等于类型或属性不受支持，也不据截断摘录补全枚举。

### 输入绑定排查

排查输入参数问题时逐项核对 `ALIYUN::BSS::ResourcePackage` 各属性的 `Ref` 绑定与语义，勿误用 `ALIYUN::BSS::WaitOrder` 的 `OrderIds`、`CancelOnDelete` 等输入。属性名与模板参数逻辑 ID 不是同一概念：先按调用方明确给出的参数名核对绑定，再检查下游引用是否指向本资源已声明的输出。调用方明确要求写入的属性逐项保留（即使等于默认值）；限定只使用指定字段时，参数定义只写 `Type` 与明确要求的 `AllowedValues`、`NoEcho`，不自行补 `Description`、`Required`、`Default` 等未要求字段，外部必填以省略 `Default` 表达。本页取舍建议只适用于未指定的可选项。

## 到期续用：自动续费配置排查

决定“到期后不再另行续费”前先确认续用路径已落实：`AutoRenew` 默认 `false`，只填购买时长或续费时长都不等于开启续费；未显式开启又不在到期前手动续费，到期后自动转按量、过期额度作废不退款（见“三种费用后果”）。两条路径：

- **栈内自动续费**：显式声明 `AutoRenew: true`；续费时长与单位按“依赖与约束”的单位组合边界核对，未填项的默认行为以官方定义为准。
- **到期前手动续费**：不依赖栈开关，按[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)的续费管理操作在到期前完成；可续费时长与入口以该文档和真实订单为准。

按序排查：

1. **认准开关字段**：是否自动续费只由布尔属性 `AutoRenew` 决定；`Duration`+`PricingCycle` 是本次购买时长与计价单位，`AutoRenewPeriod`+`AutoRenewPeriodUnit` 是开启后每次续费的时长与单位，均不触发续费。两组字段各自独立取值，不要用购买时长推断续费时长。
2. **开关绑定与类型**：`AutoRenew` 须由同语义布尔续费开关驱动（类型承接见“依赖与约束”）；控制是否订购/交付的字符串条件开关不是续费开关（见“输入绑定排查”）。发现误绑先恢复布尔续费开关，再核对下游引用目标。
3. **按更新边界补救**：`AutoRenew`、`AutoRenewPeriod`、`AutoRenewPeriodUnit` 允许更新，漏开可在到期前更新栈补开；`Duration`、`PricingCycle` 不允许更新，买错时长或计价单位不能原地改，按退订、新购等管理规则处置。到期后额度作废不退款，事后改开关不能恢复已作废额度，后续续用按续费管理文档与真实订单核实。
4. **核对真实订单与账单**：续费周期与单位的合法组合、续费是否扣款成功、到期后能否连续抵扣，模板校验与更新栈成功都无法证实；须核对真实续费订单支付状态、资源包有效期与账单抵扣记录后再下结论，不承诺续费成功或连续抵扣。

取证分工：字段语义、默认值与“允许更新”列查官方 ROS 资源定义，到期后果与续费、退订操作查资源包管理文档，扣款与抵扣结果查真实订单和账单；查不到续费订单不等于续费已生效。

## 输出与后续编排

可用输出为 `InstanceId`（资源包实例 ID）与 `OrderId`（购买订单 ID），只能用 `Fn::GetAtt` 从已声明的本资源读取，不能指向参数、伪参数、属性名或输出名。创建类与等待类资源的返回能力按各自官方定义核对；`ALIYUN::BSS::WaitOrder` 官方无 `Fn::GetAtt` 输出，不要套用 `InstanceId`/`OrderId`。

需等订单支付或资源生产完成后再执行后续步骤时，把 `OrderId` 列入 `ALIYUN::BSS::WaitOrder` 的 `OrderIds`，见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 易错边界

- 凭产品名称或常识推断编码、规格或时长，不经商品接口核对；`Duration` 与 `PricingCycle` 单位不配套。
- 只填购买时长或续费时长却未显式开启 `AutoRenew`，误以为到期自动续用（见“到期续用”）。月付、关闭自动续费只是常见示例，不是产品全局限制：`PricingCycle` 支持 `Year`，`AutoRenew` 可为 `true`。
- 只凭用量预估和价格下单，未先核对账单中的计费项、地域与产品/实例类型是否都在抵扣范围内；指定未来 `EffectiveDate` 后误以为生效前费用也被抵扣。
- 额度用尽或到期后误以为停止计费；实际自动转按量，过期额度作废不退款。
- 条件控制是否订购时，资源与引用其输出的输出项须挂接同一 `Condition`（资源侧与 `Type` 同级、输出侧与 `Value` 同级，不写进 `Value` 或 `Fn::GetAtt` 内部），否则条件为假时资源未创建、输出无取属性目标；按条件取值的属性用 `Fn::If`，分支值类型须满足目标属性约束（如 `AutoRenew` 为 Boolean）。
- 把资源创建成功当作抵扣已生效，或把模板离线校验当作库存、价格、权限已验证。
