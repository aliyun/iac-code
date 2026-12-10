# 资源包选购与 ROS 订购

- 返回产品入口：[阿里云费用中心（BSS）](knowledge://clouds/aliyun/products/bss/bss.md)

## 何时采用

资源包（抵扣包）是预付费商品：先购买指定云产品的用量额度，再抵扣后续按量用量，适合用量可预估、想降低按量成本的场景。`ALIYUN::BSS::ResourcePackage` 只订购资源包，不创建 ECS、RDS 等业务实例，抵扣范围以所购资源包的商品定义为准。资源包类型、适用场景、购买、续费、预警、有效期查看与退订等管理操作见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。

- **复用已有资源包**：账号已有目标产品可用资源包时，直接复用其抵扣额度，不在栈中重复购买；在费用中心核对有效期与剩余额度。
- **同栈订购**：确需新购时在栈中声明 `ALIYUN::BSS::ResourcePackage`。创建即产生真实购买订单，部署前先确认目标产品、规格、时长与费用；实际扣费与生效以订单和账单为准。退订与退费按资源包管理规则处理，不要假设删除栈会自动退款。
- 只需判断优惠券抵扣或预算时走[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)，不要用订购动作代替查询；订单已在别处创建、只需等待支付时改用 `ALIYUN::BSS::WaitOrder`，见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 依赖：先核对商品组合

资源包商品由 `ProductCode` + `PackageType` + `Specification` + `Duration` 组合定义，四个属性均必填，取值必须构成目标产品实际在售的有效组合，并与商品查询接口返回一致，不能凭产品名称或常识推断：

- `ProductCode` 取 [QueryProductList](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-queryproductlist) 返回的 `ProductType`。
- `PackageType` 取 [DescribeResourcePackageProduct](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-describeresourcepackageproduct) 返回 `ResourcePackage` 对象的 `Code`。
- `Specification` 取同一接口返回 `Specification` 的 `Value`。
- `Duration` 属于该接口 `AvailableDuration` 返回的 `Value` 集合，单位与 `PricingCycle` 配套。

这些接口只核对组合的存在性与合法取值，不保证任何具体组合当前可购；库存、价格与账号权限须另行确认。属性层级、必填性与输出以[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)为准；查询顺序与瞬时故障重试见[产品入口](knowledge://clouds/aliyun/products/bss/bss.md)。

## 会改变配置结论的约束

以下属性均直接位于 `Resources.<逻辑ID>.Properties` 下，没有嵌套配置对象或列表项；不要按 BSS OpenAPI/SDK 的参数名推断 ROS 属性层级。

- 必填：`ProductCode`、`PackageType`、`Specification`（String）与 `Duration`（Integer，模板参数用 `Number` 类型承接，不要用 String 参数替代）。
- `PricingCycle`：可选，`AllowedValues: ["Month", "Year"]`，默认 `Month`。用户明确选择月付或年付时，即使等于默认值也要显式写入；`Duration` 的单位必须与它配套。
- `AutoRenew`：Boolean，默认 `false`（不自动续费）；模板参数用 `Boolean` 类型承接，不要用 String 参数替代。
- `AutoRenewPeriod` 与 `AutoRenewPeriodUnit` 仅在 `AutoRenew` 为 `true` 时有意义，须成对核对；关闭自动续费时不要填写。`AutoRenewPeriodUnit` 取 `Month`/`Year`，默认 `Month`；`AutoRenewPeriod` schema 整体 `AllowedValues: [1, 2, 3, 6]`，单位 `Year` 时取 1、2、3，单位 `Month` 时取 1、2、3、6，默认 1（分单位取值与默认值见 [ROS CDK ResourcePackageProps](https://cdk.alibabacloud.com/csharp/ROS-CDK-bss/Structs/ResourcePackageProps/)）。
- `EffectiveDate`：可选，指定生效日期，ISO 8601 UTC 格式 `yyyy-MM-ddTHH:mm:ssZ`；不指定时立即生效。
- 其他部署模式的条件必选项依据官方资源定义逐项核对；本页约束仅适用于 `ALIYUN::BSS::ResourcePackage`。

完整属性定义与更新行为见[官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)。

## 输出与后续编排

可用输出为 `InstanceId`（资源包实例 ID）与 `OrderId`（购买订单 ID），用 `Fn::GetAtt` 获取，例如 `{"Fn::GetAtt": ["<已声明资源逻辑ID>", "InstanceId"]}`；被取属性的目标必须是已声明的该资源，不能是参数或伪参数。

需要等订单支付或资源生产完成后再执行后续步骤时，把 `OrderId` 列入 `ALIYUN::BSS::WaitOrder` 的 `OrderIds`，见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 易错边界

- 凭产品名称或常识推断编码、规格或时长，不经商品接口核对。
- `Duration` 与 `PricingCycle` 单位不配套，或用 String 参数承接 Integer/Boolean 属性。
- `AutoRenew` 为 `false` 时仍填写续费时长/单位，或启用续费但时长与单位不匹配。
- 月付、关闭自动续费只是常见示例配置，不是产品全局限制：`PricingCycle` 支持 `Year`，`AutoRenew` 可为 `true`。
- 用条件控制是否订购时，资源与引用其输出的输出项必须挂接同一 `Condition`，否则条件为假时资源未创建、输出无取属性目标；资源的 `Condition` 与 `Type`、`Properties` 同级，输出的 `Condition` 与 `Value` 同级，不得写进 `Value` 或 `Fn::GetAtt` 表达式内部。按条件取值的属性用 `Fn::If`，分支值类型须满足目标属性约束（如 `AutoRenew` 为 Boolean）。
- 把资源创建成功当作抵扣已生效，或把模板离线校验当作库存、价格、权限已验证。
