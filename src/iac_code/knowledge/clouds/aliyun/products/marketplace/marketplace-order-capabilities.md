# 云市场订单能力与约束

本页整理 `ALIYUN::MarketPlace::Order` 中会改变设计、配置或排查结论的字段与边界，适用于需要在 ROS 原生模板中创建云市场商品订单的场景。本页不复制完整属性表；未列出的字段、版本差异和嵌套结构以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)为准。

## 何时采用

- 新环境需要在资源栈内开通云市场商品，且购买决策应随栈版本化时，采用本资源。
- 订单已由采购流程或既有栈管理时，不要重复创建 `ALIYUN::MarketPlace::Order`；把既有订单信息交给实际部署或使用它的资源。
- 目标商品没有可用的 ROS 部署资源时，先核对商品交付方式和官方资源目录；不能把订单资源当作部署、授权或运行资源替代品。

## 订单定位与输出

- `ProductCode` 与 `SkuCode` 分别定位云市场商品和规格（SKU），二者须属于同一商品的有效组合。模板应把它们作为调用方输入，而不是固化示例编码。
- 官方摘要列出的输出属性为 `OrderId`。下游需要订单标识时，从已声明的订单资源读取 `OrderId`；不要把它写入订单资源的 `Properties`，也不要把 API 字段当作 ROS 输出。
- 该资源没有强制的 ROS 资源依赖，可独立声明；商品自身是否需要配套云资源，以对应商品和产品的资源定义为准。

## 付费与周期

- `ChargeType` 可选，官方摘要给出的默认值为 `Prepaid`。常见示例包括 `Prepaid`、`PrePaid`、`Postpaid`、`PostPaid`、`Subscription` 等；完整、区分大小写的取值以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)为准。
- 官方摘录明确：`ChargeType` 为 `Postpaid` 时忽略 `Duration` 与 `PricingCycle`。该结论仅按原文适用于这一精确取值，不推广到其他后付费拼写；未确认组合先查官方定义。
- `PricingCycle` 可选且无默认值，官方摘录给出的取值为 `Month`、`Year`。不要因常见商品按月售卖而默认写成 `Month`。
- `Duration` 可选，官方范围为 1–100。官方摘要未说明其计量单位与 `PricingCycle` 的换算关系；需要精确单位时查询官方资源定义或商品购买页。
- `Quantity` 可选，官方默认值为 `1`。购买需求已指定数量时，不要依赖默认值表达该需求。
- 官方 schema 未列出 `PayPeriod`、`PayPeriodUnit`、`RenewPeriod`、`ExtraParams` 等字段。遇到这些需求时，先核对当前资源 schema 与商品说明，不能把未列出字段写入 `ALIYUN::MarketPlace::Order`。

## 自定义参数

`Preference` 为 map 型可选字段，用于商品自定义参数。官方摘要未给出内部键结构，且不同商品可能不同。使用前应核对目标商品文档或 ROS `GetResourceType`；不要把 SDK 参数名、API 字段或其他产品的属性直接映射进来。

## 容易踩什么坑

- 缺少 `ProductCode` 或 `SkuCode` 不满足资源 schema。应回到商品页或订单接口确认编码，而不是用商品名称、URL 片段或实例 ID 替代。
- 编码不匹配时，模板无法从编码本身推断 `ProductCode` 与 `SkuCode` 是否对应；应以商品页、规格页或订单接口为准。
- `ChargeType` 为 `Postpaid` 时写入 `Duration` 或 `PricingCycle` 不生效。排查时先确认实际取值是否为官方规则指定的精确拼写。
- 自定义参数不生效时，优先检查 `Preference` 的键是否符合目标商品要求；不要通过增加未声明属性绕过。
- 字段合法不代表商品可购、账号有权购买、支付成功或商品完成交付。库存、权限、计费和订单状态应在云市场或订单链路中确认。

## 官方来源

- [ALIYUN::MarketPlace::Order 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)：字段、默认值、取值范围与输出。
- [云市场](https://help.aliyun.com/zh/marketplace/)：平台定位、商品选购与服务监管说明。
