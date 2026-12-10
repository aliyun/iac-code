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
- `EffectiveDate` 指定生效日期，不指定时立即生效。自动续费、指定生效日期等可选能力仅在用户要求且满足启用条件时写入模板，不主动补齐默认值。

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

## 官方资料

- [ALIYUN::BSS::ResourcePackage（ROS 资源定义：属性类型、约束与输出）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)
- [资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)
- 取值组合核对：BSS OpenAPI `QueryProductList`、`DescribeResourcePackageProduct`（字段对应关系见上述资源文档）。
