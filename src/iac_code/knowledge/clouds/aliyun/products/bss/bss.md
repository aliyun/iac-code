# 阿里云费用中心（BSS）

阿里云交易和账单管理 API（BSS，OpenAPI 产品名 `BssOpenApi`）管理交易订单、账单、优惠券与资源包。在 IaC 场景里覆盖三类性质不同的操作，不要混用：

- **只读查询**：查优惠券及其适用商品、查产品与资源包商品定义，用于预算判断与选购前核对，不下单、不动用券、不产生费用。
- **ROS 订购**：`ALIYUN::BSS::ResourcePackage` 购买预付费资源包，创建即产生真实购买订单，实际扣费、抵扣与生效以订单和账单为准。
- **订单编排**：`ALIYUN::BSS::WaitOrder` 等待既有订单支付与关联资源生产完成，本身不创建订单、不产生新购买。

## 核心选型与导航

- **判断优惠券能否抵扣目标费用、估算需补现金**：[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)。能抵什么按券的实际返回字段判断，不按券名或面值推断；查询优惠券不会领取、使用或验证实际结算抵扣。
- **复用已有资源包还是同栈订购**：资源包是“先买额度、后抵用量”的预付费商品，适合用量可预估的按量付费产品。先在费用中心确认账号是否已有目标产品的可用资源包；确需新购、且商品组合已核实真实在售时，才在栈中使用 `ALIYUN::BSS::ResourcePackage`。选购、商品组合核对与续费配置见[资源包选购与 ROS 订购](knowledge://clouds/aliyun/products/bss/resource-packages.md)；适用场景、有效期与退订规则见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。
- **让栈等待既有订单支付、资源生产完成**：订单已在控制台或其他渠道创建，或栈内后续步骤依赖支付到账时，用 `ALIYUN::BSS::WaitOrder`。它依赖真实订单 ID 列表，可承接资源包输出的 `OrderId`；删栈时是否取消未支付订单由 `CancelOnDelete` 决定（默认 `true`，已支付订单被忽略）。`OrderIds`、`CancelOnDelete`、`WaitForOrderProduced` 均不允许更新：迁移既有等待编排或更换订单列表、删除联动开关不能按原地更新处理，移除旧等待配置前先评估并保护既有未支付订单。删除语义、迁移处置与生产支持范围见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 查询依据与重试

1. ROS 属性名、类型、必填性、`AllowedValues` 与输出以官方 ROS 资源 schema（`GetResourceType` 或各专题链接的官方资源文档）为准；必需但未确认的字段先查 schema，无法确认时明确标为待确认，不填猜测值。
2. 商品取值组合的核对用 BSS OpenAPI（`QueryProductList`、`DescribeResourcePackageProduct`）；API 返回是取值来源，不是 ROS 属性层级的依据，两套依据不混用。
3. 元数据或文档服务瞬时失败（如 `temporarily unavailable`、`Temporary failure in name resolution`）时，短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障或将相关字段标为待确认，不据此判定 API 或资源不受支持，也不改用猜测值。
4. 查询失败、权限不足或分页未读完不能解释为“没有数据”；保留未知项并明确说明，不编造结果。

## 校验边界

模板离线校验（JSON 可解析、结构、参数类型与引用表达式核对）通过，不代表商品库存、价格、账号权限、部署或运行时健康已验证；实际订购、抵扣与生效以订单和账单为准。资源创建成功只代表订单已提交，不代表已支付或抵扣已生效。
