# 订购预付费资源包（ALIYUN::BSS::ResourcePackage）

- 返回主参考：[阿里云费用中心](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

为目标云产品购买预付费抵扣包，用于抵扣后续用量；创建即产生真实购买订单，实际扣费与生效以订单和账单为准。资源包的概念、类型、适用场景与购买、续费、预警、有效期查看、退订等管理操作见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。只需查询商品定义或价格而不订购时，使用 BSS OpenAPI 查询接口，不要创建该资源。

## 商品组合核对（部署前必做）

四个必填属性直接位于 `Properties` 下，没有嵌套配置对象或列表项；不要按 BSS OpenAPI/SDK 的参数名推断 ROS 属性层级。四个取值必须构成目标产品实际售卖的有效组合，并与商品查询接口返回一致：

- `ProductCode` 等于 `QueryProductList` 返回的 `ProductType`。
- `PackageType` 等于 `DescribeResourcePackageProduct` 返回的 `ResourcePackage` 对象的 `Code`。
- `Specification` 等于 `DescribeResourcePackageProduct` 返回的 `Specification` 的 `Value`。
- `Duration` 属于该接口 `AvailableDuration` 返回的 `Value` 集合，并与 `PricingCycle` 的周期单位配套。

这些接口用于核对组合的存在性与合法取值，不保证任何具体组合当前可购；不能凭产品名称或常识推断取值。查询失败、权限不足或分页未读完不能解释为“没有该商品”；保留未知项并明确说明，不编造结果。

## 计费周期与时长

- `PricingCycle` 取值 `Month`、`Year`（schema `AllowedValues: ["Month", "Year"]`），默认 `Month`；用户明确指定月付或年付时，即使等于默认值也显式写入。
- `Duration` 为 Integer，用 ROS `Number` 类型参数承接，不要用 String 参数替代；单位与计费周期一致。

## 自动续费与生效日期

- `AutoRenew` 为 Boolean（`true`/`false`），默认 `false`（不自动续费），用 `Boolean` 参数承接。
- `AutoRenewPeriod` 与 `AutoRenewPeriodUnit` 仅在启用自动续费时配置，两者须成对核对；`AutoRenew` 为 `false` 或未启用时不要填写。
- `AutoRenewPeriodUnit` 取值 `Month`、`Year`（schema `AllowedValues: ["Month", "Year"]`），默认 `Month`。
- `AutoRenewPeriod` 为续费时长，schema 整体 `AllowedValues: [1, 2, 3, 6]`；`AutoRenewPeriodUnit` 为 `Year` 时有效值为 1、2、3，为 `Month` 时的完整合法组合在所供官方摘要中被截断，使用前按[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)确认，不据摘录推断。
- `EffectiveDate` 指定生效日期，不指定时立即生效；官方定义日期采用 ISO8601 标准并使用 UTC 时间，格式为 `yyyy-MM-ddTHH:mm:ssZ`。比较旧包到期与新包生效时，使用同一 UTC 时间轴核对，不要只用本地日期或日期字符串造成衔接误判。自动续费、指定生效日期等可选能力仅在用户要求且满足启用条件时写入模板，不主动补齐默认值。
- [官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)属性表区分可更新项与购买项：`AutoRenew`、`AutoRenewPeriod`、`AutoRenewPeriodUnit` 允许更新；`ProductCode`、`PackageType`、`Specification`、`Duration`、`PricingCycle`、`EffectiveDate` 不允许更新。核心购买组合或生效安排变化不能通过更新既有 ROS 资源改写，须另下订单；续费项虽可更新，仍须满足商品条件。

## 保留旧包并另购同类型新包：重叠期抵扣与生效衔接

存量资源包仍在有效期内且后续需要继续抵扣同类用量、旧包即将到期需要承接，或需更换购买组合时，先按“保留旧包 + 另购新包”评估，而不是删除旧包或试图修改旧包购买参数；另为新包声明独立资源逻辑 ID，旧包保留原有资源声明、实例与订单标识的管理边界。官方[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)说明：同类型资源包可以叠加购买并按到期时间顺序管理，即将过期的资源包优先被抵扣；资源包仅支持抵扣生效后产生的费用，额度用尽或到期后对应云产品或计费项自动转按量付费。给出迁移结论前逐项核对以下信息，任一项缺少时保留待确认，不直接承诺“新包会接上”：

- 两包是否同类型：至少核对 `ProductCode` 与 `PackageType`，并结合商品查询返回确认类型含义。同类型叠加与“先到期先抵扣”只适用于同类型资源包；类型不同或抵扣范围不同，须分别按各自范围判断。
- 抵扣范围是否覆盖同一用量：资源包要求与被抵扣资源的地域、产品/实例类型、计费项等匹配，不支持跨区域或跨产品转移；“同类型”不保证所有目标费用都可抵扣。范围不重叠时，另购新包不能承接旧包覆盖的用量，也不能仅凭另购承诺成本节省。
- 有效期、额度与生效时点：旧包到期时间与剩余额度以实际实例或订单信息为准，新包生效时间按上文 `EffectiveDate` 规则核对，并确认是否存在其他可抵扣的同范围资源包。周期用量型与总量型的额度刷新和消耗规则不同，分别按对应类型核对，不用一个“总剩余额度”替代逐包判断。
- 新包商品条件：`ProductCode`、`PackageType`、`Specification`、`Duration`、`PricingCycle` 必须构成当前可售组合（按“商品组合核对”一节的接口核对）；需要指定生效日期时，先核实目标商品和订单是否支持该生效安排及可设置范围，证据不足时不要承诺可指定。

重叠期与空档的判断：

- 同类型多包重叠时，按实际到期先后说明抵扣顺序：到期更早的包优先被抵扣，不能按购买时间或新旧关系排序；叠加不等于额度合并，也不改写各自有效期。不要把新包已购买解释成旧包已被替换、额度已合并或已作废。
- 新包只抵扣其生效后产生的费用，不追溯抵扣生效前费用。要求连续抵扣时，新包生效时点不得晚于旧包到期时点，并在部署后核对订单与实例的实际生效状态；旧包到期且新包尚未生效、又没有其他可抵扣的匹配包时，期间相关用量自动转按量付费，留下按量计费空档。
- 不承诺额度从旧包转移到新包、旧包退款或新包替换旧包。官方说明资源包超过有效时长会作废、作废后无法退款也不能继续使用；旧包退订、退款或删除按资源包管理规则和实际订单处理，不在模板属性中断言结果。

模板与既有资源保护：

- 若目标只是同一资源包继续有效，先评估既有自动续费或官方续费管理操作；核心购买组合、规格、周期或生效安排需要变化时，因购买项不可更新（见上文可更新边界），用新建 `ALIYUN::BSS::ResourcePackage` 资源另下订单承载，仅调整自动续费不会改变已购类型、规格、时长或生效日。
- 该 ROS 类型用于创建资源包实例，所列属性没有绑定或导入既有实例的字段。旧包由本栈声明且仍需抵扣时，在其有效期内不要删除对应资源；旧包由原栈、控制台或其他流程管理时，保留其原有管理边界，不要另建 `ALIYUN::BSS::ResourcePackage` 来“接管”旧包——再次创建只会生成新的购买订单。
- 新增资源需要等待订单就绪时，只把新包自己的 `OrderId` 传给 `ALIYUN::BSS::WaitOrder` 的 `OrderIds`；旧包订单不在本栈产生时，不要为它编造引用。等待行为见[等待订单就绪](knowledge://clouds/aliyun/products/bss/wait-order.md)。

本节仅适用于保留既有资源包并另购同类型新包的迁移场景；不同类型、不同抵扣范围或无需持续抵扣的场景，不要套用叠加优先级和无缝衔接结论。

## 输出与衔接

- `InstanceId`：资源包实例 ID；`OrderId`：购买产生的订单 ID。写法为 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "InstanceId"]}` 或 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "OrderId"]}`，目标必须是已声明的该资源，不能是参数或伪参数。
- `OrderId` 可作为 `ALIYUN::BSS::WaitOrder` 的 `OrderIds` 输入，让后续步骤等待订单支付后再继续，见[等待订单就绪](knowledge://clouds/aliyun/products/bss/wait-order.md)。
- 用条件切换购买方案时，取 `InstanceId`/`OrderId` 的输出须与资源挂接同一条件，避免条件为假时资源未创建而输出无取属性目标。

## 常见示例：按月计费、关闭自动续费

场景：订购单个资源包、按月计费、明确关闭自动续费。六个属性全部绑定调用方提供的参数（不设 `Default`），模板不预置商品取值，取值先按上文接口核对。可在参数上用 `AllowedValues` 在校验阶段锁定输入：计费周期参数仅允许 `["Month"]`、自动续费开关参数仅允许 `[false]`。这两处只是本示例的输入约束，不是产品全局限制——产品层面 `PricingCycle` 还支持 `Year`，`AutoRenew` 可为 `true`。关闭自动续费时不声明 `AutoRenewPeriod` / `AutoRenewPeriodUnit`。

最短片段（占位符替换为业务模板中已声明的名称）：

```json
"Properties": {
  "ProductCode": {"Ref": "<产品代码参数>"},
  "PackageType": {"Ref": "<资源包类型参数>"},
  "Specification": {"Ref": "<规格参数>"},
  "Duration": {"Ref": "<时长参数>"},
  "PricingCycle": {"Ref": "<计费周期参数>"},
  "AutoRenew": {"Ref": "<自动续费开关参数>"}
}
```

输出取实例 ID 用 `{"Fn::GetAtt": ["<资源包逻辑ID>", "InstanceId"]}`；如需订单号可另行输出 `OrderId`。其他部署模式的条件必选项依据官方资源定义逐项核对；本页约束仅适用于 `ALIYUN::BSS::ResourcePackage`。

## 易错点

- 凭产品名称或常识推断商品组合，或四个必填项任一取值不在接口返回集合内，导致下单失败。
- 关闭自动续费仍填写续费时长，或续费时长与 `AutoRenewPeriodUnit` 单位不匹配。
- 用 String 参数承接 `Duration`，或把示例中的 `AllowedValues` 当成产品完整枚举白名单。
- 误以为另购同类型新包会替换或清空旧包，未先核对 `ProductCode`/`PackageType`、抵扣范围、实际有效期与生效时点就承诺无缝衔接。
- 让新包生效时间晚于旧包到期而留下按量计费空档；旧包到期、新包未生效且无其他匹配包时自动转按量。
- 试图用栈更新修改旧包购买项完成“迁移”、在旧包仍需抵扣的有效期内删除其资源，或为“接管”既有资源包而重复创建 `ALIYUN::BSS::ResourcePackage` 生成新订单。

## 官方资料

- [ALIYUN::BSS::ResourcePackage（ROS 资源定义：属性类型、约束与输出）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)
- [资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)
- 取值组合核对：BSS OpenAPI `QueryProductList`、`DescribeResourcePackageProduct`（字段对应关系见上述资源文档）。
