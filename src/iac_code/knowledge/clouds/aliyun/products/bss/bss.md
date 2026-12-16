# 阿里云费用中心（BSS）

阿里云交易和账单管理 API（BSS，OpenAPI 产品名 `BssOpenApi`）管理交易订单、账单、优惠券与资源包。IaC 场景先区分操作性质：只读查询用于优惠券、商品与资源包定义核对及预算判断，不下单、不产生费用；`ALIYUN::BSS::ResourcePackage` 创建真实购买订单；`ALIYUN::BSS::WaitOrder` 只等待既有订单，不创建订单。选中资源后只读对应专题；专题已核对官方资料并给出常用选型、字段语义、默认值与边界，无冲突或缺项时不再全库检索或重复抓取官方页面。

## 核心选型与导航

- **判断优惠券能否抵扣目标费用、估算需补现金**：查[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)。适用性按券的实际返回字段判断，不按券名或面值推断；查询动作不会领取、使用或验证实际结算抵扣。
- **复用已有资源包还是同栈订购**：资源包适合账单核对后可预估、且确实落在抵扣范围内的按量费用。复用前核对抵扣范围、剩余额度与有效期；确需新购才用 `ALIYUN::BSS::ResourcePackage`，创建即产生真实购买订单，实际扣费与生效以订单和账单为准。买前匹配、生效时机、错配/超额/过期后果与续费见[资源包选购与 ROS 订购](knowledge://clouds/aliyun/products/bss/resource-packages.md)；官方适用场景与管理规则见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。
- **让栈等待既有待支付订单支付完成**：用 `ALIYUN::BSS::WaitOrder`；本条已含选型结论，字段细节、输出与排障见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)，冲突或缺项时再查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)。常用判断：
  - 只承接真实待支付订单（别处创建或同栈下单输出）；已支付无需等待，需新购资源包改用 `ALIYUN::BSS::ResourcePackage` 订购。
  - 下游依赖生产完成才显式开启 `WaitForOrderProduced`，并核对官方列明范围。
  - 删栈默认取消未支付订单且忽略已支付订单。

## 关键约束

- ROS 资源属性、必填性、取值与输出以官方 ROS 资源 schema 为准；商品编码、规格与时长等业务取值来自 BSS OpenAPI（如 `QueryProductList`、`DescribeResourcePackageProduct`），两套依据不混用。ROS 资源类型名不是 API 动作名。
