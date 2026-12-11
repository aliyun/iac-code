# 云市场订单操作决策

本页整理在 ROS 中使用 `ALIYUN::MarketPlace::Order` 时的同栈下单、复用已有订单、依赖、条件与查询判断。字段级取值、默认值和忽略规则见[云市场订单能力与约束](knowledge://clouds/aliyun/products/marketplace/marketplace-order-capabilities.md)。

## 同栈创建或复用已有订单

- **同栈创建**：当购买动作应随资源栈创建、销毁或审计时，在栈内声明订单资源，并把商品编码、规格、周期和数量作为环境输入传递。
- **复用已有订单**：当订单由采购流程或既有栈管理时，不要新建订单资源。将既有订单号或商品信息作为输入传给实际部署或使用它的资源；若目标产品没有可引用的 ROS 资源，如实说明边界，不要用订单资源替代部署资源。
- **混合场景**：同一栈只创建实际需要的一笔订单；重复商品、多规格或多环境需求应分别确认商品与 SKU 后再声明，不要复制订单来传递引用。

## 依赖与条件

- 订单资源可独立声明。只有当后续资源必须在订单完成之后才能创建时，才建立显式依赖；不要给所有资源添加无业务意义的依赖。
- 需要按环境跳过购买时，先定义条件，再把同一条件同时用于订单资源和引用该订单的输出，保证二者一起创建或跳过。
- 下游资源需要订单标识时，使用已声明订单资源的输出；具体读取与防误用见[云市场订单能力与约束](knowledge://clouds/aliyun/products/marketplace/marketplace-order-capabilities.md)。
- 商品自定义参数经 `Preference` 传递前，先确认目标商品接受的键和值；无法确认时保留调用方输入，不在模板中补造键名。

## 查询与确认

1. 商品功能、交付方式、服务周期、计费条款以及有效的商品与规格编码，先在云市场商品页或[云市场文档](https://help.aliyun.com/zh/marketplace/)确认。
2. 字段级约束、`Preference` 子键、完整取值或版本差异，以当前 ROS schema 和[`ALIYUN::MarketPlace::Order` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)为准；在可调用 ROS API 的环境中，可用 `GetResourceType` 查询该资源类型。
3. 库存、购买资格、支付和订单交付结果以云市场控制台或实际云端返回为准，不用离线模板结果替代。
4. 官方来源冲突或证据不足时，保留未知并说明查询入口；不要凭其他产品、API 或 SDK 字段推断 ROS 层级。

## 容易踩什么坑

- 每个订单资源对应一笔新订单；复用已有订单时不要在同栈重复声明，也不要臆造“导入”属性。
- 条件下单时，订单资源与读取 `OrderId` 的输出未使用同一条件，会在跳过环境中留下无效引用。
- 在未确认键结构时硬编码 `Preference`，或把 API/SDK 参数直接映射为 ROS 属性，可能导致结构或商品自定义参数不生效。
- 模板结构检查只能确认 JSON、引用和条件的一致性，不能证明商品可购、已支付或部署成功；云端结果以订单和商品实际状态为准。

## 官方来源

- [ALIYUN::MarketPlace::Order 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)：属性、枚举、范围与输出。
- [云市场](https://help.aliyun.com/zh/marketplace/)：产品定位、商品选购与服务监管说明。
