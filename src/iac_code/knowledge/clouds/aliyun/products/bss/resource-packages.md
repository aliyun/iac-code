# 资源包选购与 ROS 订购

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

资源包（抵扣包）是预付费商品：先购买指定云产品的用量额度，再抵扣后续按量用量，适合账单核对后用量可预估、且费用确实落在抵扣范围内的场景；是否下单还须对比资源包价格与预计按量费用，不能只因“名义上更优惠”而购买。`ALIYUN::BSS::ResourcePackage` 只订购资源包，不创建 ECS、RDS 等业务实例，抵扣范围以所购资源包的商品定义为准。资源包类型、适用场景、购买、续费、预警、有效期查看与退订等管理操作见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。

- **复用已有资源包**：账号已有目标产品可用资源包时，先核对其抵扣范围、剩余额度与有效期，再复用额度，不在栈中重复购买。
- **同栈订购**：确需新购时在栈中声明 `ALIYUN::BSS::ResourcePackage`。创建即产生真实购买订单，部署前先完成买前抵扣匹配与生效时机判定，并确认目标产品、规格、时长与费用；实际扣费与生效以订单和账单为准。退订与退费按资源包管理规则处理，不要假设删除栈会自动退款。
- 只需判断优惠券抵扣或预算时走[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)，不要用订购动作代替查询；订单已在别处创建、只需等待支付时改用 `ALIYUN::BSS::WaitOrder`，见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 选购前：先判定能否真正抵扣

下单前不要只看产品名称、规格和价格，先完成“账单费用 → 资源包抵扣范围”的逐项核对；任一维度不匹配就先暂停下单，另选匹配商品或继续按量付费：

1. **定位费用来源**：在费用与成本控制台的账单详情中查看过去 3-6 个月或更长时间，确认按量费用主要来自哪些计费项，并记录其用量、地域与产品/实例类型。费用来源不清时先补齐账单查询，不凭资源名称或使用习惯推断。
2. **核对抵扣范围**：将账单中的计费项、地域、产品/实例类型与目标资源包适用范围逐项比对。官方明确要求资源包与被抵扣资源的地域、产品/实例类型、计费项匹配，否则无法抵扣；不支持跨区域或跨产品转移，不要把“同属一个云产品”或“规格更大”当作匹配依据。
3. **确认额度与有效期**：基于账单和历史趋势估算未来用量，并预留超额保护。已有可用资源包时先核对有效期与剩余额度；同类型资源包可叠加购买，并按到期时间顺序管理，临近到期的优先抵扣。额度按周期刷新、希望每周期稳定抵扣的用量通常选周期用量型（按小时/按天/按月）；更关注一段有效期内累计抵扣的通常选总量型。
4. **选择生效时机**：
   - **立即生效**：不指定 `EffectiveDate`，资源包立即生效，适合当前已在消耗、希望尽快开始抵扣的用量。
   - **定时生效**：指定未来的 ISO 8601 UTC 日期，适合计划在未来才开始消耗的用量；生效前产生的按量费用不在抵扣范围内。

以上抵扣规则与账单分析来源为[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)；`EffectiveDate` 不指定则立即生效，指定未来时间仅抵扣生效后费用且不允许更新，格式与完整定义见[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)。

### 三种费用后果

- **错配**：地域、产品/实例类型或计费项不匹配时，资源包额度不能抵扣目标费用，原费用继续按量计费；跨区域、跨产品不支持转移。
- **超额**：额度用尽后，对应云产品或计费项自动转为按量计费，超出部分不会被资源包抵扣；可设置资源包余量预警，避免意外成本。
- **过期**：到期后同样自动转为按量计费；超过有效期的额度作废，不能继续使用，也不能退款。删除栈或删除 ROS 资源不改变资源包退订与退费规则。

## 依赖与约束

资源包商品由 `ProductCode` + `PackageType` + `Specification` + `Duration` 组合定义，四个属性均必填，取值必须构成目标产品实际在售的有效组合，并与商品查询接口返回一致，不能凭产品名称或常识推断：

- `ProductCode` 取 [QueryProductList](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-queryproductlist) 返回的 `ProductType`。
- `PackageType` 取 [DescribeResourcePackageProduct](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-describeresourcepackageproduct) 返回 `ResourcePackage` 对象的 `Code`。
- `Specification` 取同一接口返回 `Specification` 的 `Value`。
- `Duration` 属于该接口 `AvailableDuration` 返回的 `Value` 集合，单位与 `PricingCycle` 配套。

这些接口只核对组合的存在性与合法取值，不保证具体组合当前可购；库存、价格与账号权限须另行确认。属性层级、必填性与输出以官方 ROS 资源定义为准。

`ALIYUN::BSS::ResourcePackage` 的属性直接位于该资源的 `Properties` 下，没有嵌套配置对象或列表项；不要按 BSS OpenAPI/SDK 的参数名推断 ROS 属性层级。

- 必填：`ProductCode`、`PackageType`、`Specification`（String）与 `Duration`（Integer，模板参数用 `Number` 类型承接，不要用 String 参数替代）。
- `PricingCycle`：可选，`AllowedValues: ["Month", "Year"]`，默认 `Month`。用户明确选择月付或年付时，即使等于默认值也要显式写入；`Duration` 的单位必须与它配套。
- `AutoRenew`：Boolean，默认 `false`（不自动续费）；模板参数用 `Boolean` 类型承接，不要用 String 参数替代。
- `AutoRenewPeriod` 与 `AutoRenewPeriodUnit` 仅在 `AutoRenew` 为 `true` 时有意义，须成对核对；关闭自动续费时不要填写。`AutoRenewPeriodUnit` 取 `Month`/`Year`，默认 `Month`；`AutoRenewPeriod` schema 整体 `AllowedValues: [1, 2, 3, 6]`，单位 `Year` 时取 1、2、3，单位 `Month` 时取 1、2、3、6，默认 1（分单位取值与默认值见 [ROS CDK ResourcePackageProps](https://cdk.alibabacloud.com/csharp/ROS-CDK-bss/Structs/ResourcePackageProps/)）。
- 更新边界：`ProductCode`、`PackageType`、`Specification`、`Duration`、`PricingCycle`、`EffectiveDate` 不允许更新，创建后不能原地改购买组合或生效计划；`AutoRenew`、`AutoRenewPeriod`、`AutoRenewPeriodUnit` 允许更新。
- `EffectiveDate`：可选，ISO 8601 UTC 格式 `yyyy-MM-ddTHH:mm:ssZ`；立即/定时选择与生效前费用后果见“选购前：先判定能否真正抵扣”。
- 其他部署模式的条件必选项依据官方资源定义逐项核对；本页约束仅适用于 `ALIYUN::BSS::ResourcePackage`。

完整属性定义与更新行为见[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)。

## 输出与后续编排

可用输出为 `InstanceId`（资源包实例 ID）与 `OrderId`（购买订单 ID）。取属性目标必须是已声明的 `ALIYUN::BSS::ResourcePackage` 资源，不能是参数、伪参数、属性名或输出名；输出值使用 `Fn::GetAtt` 读取对应返回属性，不追加未被要求的输出或字段。

需要等订单支付或资源生产完成后再执行后续步骤时，把 `OrderId` 列入 `ALIYUN::BSS::WaitOrder` 的 `OrderIds`，见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 易错边界

- 凭产品名称或常识推断编码、规格或时长，不经商品接口核对；`Duration` 与 `PricingCycle` 单位不配套，或用 String 参数承接 Integer/Boolean 属性。
- `AutoRenew` 为 `false` 时仍填写续费时长/单位；月付、关闭自动续费只是常见示例配置，不是产品全局限制：`PricingCycle` 支持 `Year`，`AutoRenew` 可为 `true`。
- 只凭用量预估和价格下单，未先核对账单中的计费项、地域与产品/实例类型是否都在抵扣范围内；指定未来 `EffectiveDate` 后误以为生效前费用也会被抵扣。
- 额度用尽或到期后误以为停止计费；实际自动转按量，过期额度作废不退款。
- 用条件控制是否订购时，资源与引用其输出的输出项必须挂接同一 `Condition`，否则条件为假时资源未创建、输出无取属性目标；资源的 `Condition` 与 `Type`、`Properties` 同级，输出的 `Condition` 与 `Value` 同级，不得写进 `Value` 或 `Fn::GetAtt` 表达式内部。按条件取值的属性用 `Fn::If`，分支值类型须满足目标属性约束（如 `AutoRenew` 为 Boolean）。
- 把资源创建成功当作抵扣已生效，或把模板离线校验当作库存、价格、权限已验证。
