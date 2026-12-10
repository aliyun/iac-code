# 云市场（Alibaba Cloud Marketplace）

云市场是阿里云的软件交易及交付平台，用于选购软件、服务与解决方案，并在交易过程中提供服务监管。本文面向在阿里云 ROS 原生模板中使用 `ALIYUN::MarketPlace::Order` 创建云市场商品订单的场景：该资源表达下单输入并返回 `OrderId`，不是商品部署、授权或运行资源。适用范围是模板设计与离线结构判断；库存、账号权限、计费、支付、交付和运行状态以云端实际结果为准。产品定位见[云市场官方文档](https://help.aliyun.com/zh/marketplace/)，字段约束以[`ALIYUN::MarketPlace::Order` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)为准。

## 核心选择

- **同栈创建订单**：购买需要随 ROS 栈创建、变更和审计，或后续资源需要这笔订单的标识时，在栈内声明订单资源，并把商品、规格、计费周期和数量作为调用方输入传递。
- **复用已有订单**：订单已由外部流程管理，或商品购买前提尚未确认时，先在云市场侧确认；不要在同栈重复下单，也不要把订单资源当作“导入”或部署资源。
- **按条件跳过**：需要按环境或开关决定是否购买时，用 ROS 条件控制下单；订单资源和引用该订单的输出使用同一条件。
- **商品选型**：先在云市场商品页确认功能、交付方式、服务周期和计费条款；ROS schema 只约束下单字段，不能替代商品页的商务与交付信息。

## 关键约束

- `ProductCode` 与 `SkuCode` 必填，且须对应同一商品；取值来源、组合判断和缺失排查见[云市场订单能力与约束](knowledge://clouds/aliyun/products/marketplace/marketplace-order-capabilities.md)。
- 官方摘要目前确认的输出属性为 `OrderId`；读取方式与防误用见能力专题。
- 字段级默认值、取值、范围、忽略规则和 `Preference` 子键见能力专题，不要凭其他产品、API 或 SDK 字段补造 ROS 属性。
- 模板或 JSON 结构校验通过，不证明商品可购、账号有权、支付完成或商品已交付。

## 按需专题

- [云市场订单能力与约束](knowledge://clouds/aliyun/products/marketplace/marketplace-order-capabilities.md)：字段级能力、购买组合、自定义参数和输出。
- [云市场订单操作决策](knowledge://clouds/aliyun/products/marketplace/marketplace-order-operations.md)：同栈下单或复用已有订单、依赖、条件和查询入口。
- [ROS 模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件、依赖和输出引用的通用写法。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数类型、元数据与调用方传值方式。
- [阿里云产品索引](knowledge://clouds/aliyun/products/index.md)：其他产品入口与专题导航。

## 官方来源

- [云市场](https://help.aliyun.com/zh/marketplace/)：产品定位、商品选购与服务监管说明。
- [ALIYUN::MarketPlace::Order 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-marketplace-order#concept-48483-zh)：属性、枚举、范围与输出。
