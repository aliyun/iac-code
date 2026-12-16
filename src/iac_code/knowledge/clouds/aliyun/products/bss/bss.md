# 阿里云费用中心（BSS）

阿里云交易和账单管理 API（BSS，OpenAPI 产品名 `BssOpenApi`）管理交易订单、账单、优惠券与资源包。IaC 场景里覆盖三类性质不同的操作，不要混用：

- **只读查询**：查优惠券及其适用商品、查产品与资源包商品定义，用于预算判断与选购前核对，不下单、不动用券、不产生费用。
- **ROS 订购**：`ALIYUN::BSS::ResourcePackage` 购买预付费资源包，创建即产生真实购买订单，实际扣费、抵扣与生效以订单和账单为准。
- **订单编排**：`ALIYUN::BSS::WaitOrder` 等待既有订单支付；生产等待默认关闭，显式开启 `WaitForOrderProduced` 后才在付款后继续等待官方已列明关联资源生产。本身不创建订单、不产生新购买。

## 核心选型与导航

- **判断优惠券能否抵扣目标费用、估算需补现金**：[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)。能抵什么按券的实际返回字段判断，不按券名或面值推断；查询优惠券不会领取、使用或验证实际结算抵扣。
- **复用已有资源包还是同栈订购**：资源包是“先买额度、后抵用量”的预付费商品，适合账单核对后可预估、且确实落在抵扣范围内的按量费用。复用前核对该包抵扣范围、剩余额度与有效期；确需新购时先完成下方抵扣匹配与生效时机核对，再核实商品组合真实在售，才在栈中使用 `ALIYUN::BSS::ResourcePackage`。买前匹配清单、周期类型与立即/定时生效选择、错配/超额/过期后果、到期续费的自动续费排查见[资源包选购与 ROS 订购](knowledge://clouds/aliyun/products/bss/resource-packages.md)；官方适用场景、有效期与退订规则见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。
- **让栈等待既有订单支付、可选等待生产完成**：订单已在控制台或其他渠道创建，或栈内后续步骤依赖支付到账时，用 `ALIYUN::BSS::WaitOrder`。先确认下游依赖付款还是生产完成：生产等待默认关闭，默认只等到付款；该开关可选、非必填，下游只依赖付款或调用方未要求时省略即可，依赖生产完成才显式开启 `WaitForOrderProduced`，开启后在付款后继续等待关联资源生产，再核对关联资源是否属于官方当前列明范围（官方以“包括”列明、非穷尽清单），未列明先核实、不承诺生产完成；该开关不允许更新，须在创建等待资源时定好。它依赖真实订单 ID 列表，可承接资源包输出的 `OrderId`（资源包订单属未列明组合，等待只当付款门槛）；删栈时是否取消未支付订单由 `CancelOnDelete` 决定（默认 `true`，已支付订单被忽略）。[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)写明该类型 `Fn::GetAtt` 无返回值；它只作流程门槛，支付状态与资源标识须回到真实订单来源和关联资源侧核实。参数定义与必填语义、删除取消、子账号限制、生产等待决策与无输出排障见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。

## 关键约束与操作判断

- ROS 资源属性、必填性、取值与输出以官方 ROS 资源 schema 为准；商品编码、规格与时长等业务取值来自 BSS OpenAPI（如 `QueryProductList`、`DescribeResourcePackageProduct`），两套依据不混用。ROS 资源类型名（如 `ALIYUN::BSS::WaitOrder`）不是 API 动作名，属性 schema 查本页链接的官方 ROS 资源定义，勿按类型名检索 API 动作文档。
- 资源包选购前先从账单详情确认费用主要来源的计费项、地域与产品/实例类型，再与候选资源包的抵扣范围逐项核对；官方明确不支持跨区域或跨产品转移，错配则无法抵扣。
- 资源包仅抵扣生效后产生的费用；额度用尽或到期后自动转按量，超过有效期的额度作废且不退款。到期续用只有两条路径：显式开启 `AutoRenew`（默认 `false`，只填购买时长或续费时长不等于开启续费），或到期前手动续费；续费开关与周期的更新边界、配置排查见[资源包选购与 ROS 订购](knowledge://clouds/aliyun/products/bss/resource-packages.md)。
- `ALIYUN::BSS::WaitOrder` 等待的订单来自外部输入，创建或等待成功只推动栈流程，不生成可读取的业务字段，也不代表订单已支付、关联资源已生产或抵扣、账单结算已验证；等到付款还是等到生产完成的选型判断见[订单支付等待与删除联动](knowledge://clouds/aliyun/products/bss/wait-order.md)。
