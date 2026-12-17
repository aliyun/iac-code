# 阿里云费用中心

阿里云交易和账单管理API（BSS，OpenAPI 产品名 `BssOpenApi`）管理交易订单、账单、优惠券与资源包。常见操作分三类：查询优惠券并判断抵扣预算、通过 ROS 订购预付费资源包、在产生订单后等待订单就绪。三类操作的判断依据不同，不要混用；本页给出选型与关键约束，具体配置判断与最小片段见同目录专题。

## 优惠券查询与抵扣预算

用户询问优惠券、代金券或抵扣预算时，按需查询当前账号的券及适用条件，操作与判定见[优惠券查询与预算判断](knowledge://clouds/aliyun/products/bss/coupons.md)。券面值、剩余余额与适用商品是三件事，不要仅凭券类型或面值承诺可用于目标配置；实际抵扣以订单和账单为准。

## 订购预付费资源包：ALIYUN::BSS::ResourcePackage

该资源为指定云产品订购预付费资源包（抵扣包），用于抵扣后续用量；创建会产生真实购买订单，部署前先确认目标产品、规格、时长与费用。能否购买由商品定义决定：必填的 `ProductCode`、`PackageType`、`Specification`、`Duration` 必须构成目标产品实际售卖的有效组合，取值以 `QueryProductList` 与 `DescribeResourcePackageProduct` 的返回核对，不能凭产品名称或常识推断。创建后可用 `Fn::GetAtt` 输出 `InstanceId`（资源包实例 ID）与 `OrderId`（购买订单 ID）。

计费周期、自动续费、生效日期与月付关闭续费的常见示例，以及保留旧包并另购同类型新包时的重叠期抵扣、生效时点与既有资源保护决策，见专题[订购预付费资源包](knowledge://clouds/aliyun/products/bss/resource-package.md)；完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-resourcepackage#concept-616dd36)，资源包概念与购买、续费、预警、退订等管理操作见[资源包介绍与选购](https://help.aliyun.com/zh/user-center/resource-package-instance-management)。涉及迁移或补购时的入口提示：同类型资源包可叠加，重叠期按到期先后抵扣，且新包仅抵扣生效后费用；另购不是替换旧包，也不是额度转移或退款。先核对两包类型、抵扣范围、实际有效期与生效时点，避免新包生效晚于旧包到期而留下按量计费空档。

## 等待订单就绪：ALIYUN::BSS::WaitOrder

模板中已产生订单（如资源包购买、预付费实例下单），后续步骤需要等订单就绪后再继续时，用该资源承载等待环节；订单由外部流程产生、栈内只做等待与编排时同样适用。前提是已有真实订单 ID：`OrderIds` 必填、列表至少 1 项，可来自同栈 `ALIYUN::BSS::ResourcePackage` 的 `OrderId` 输出或调用方传入。就绪判定分两级：默认等待订单支付完成；将 `WaitForOrderProduced` 设为 `true` 时，支付后还会等待订单关联的 ROS 资源生产完成（官方文档列出目前支持的资源包括 `ALIYUN::ECS::PrepayInstance`、`ALIYUN::RDS::PrepayDBInstance`、`ALIYUN::SLB::LoadBalancer`、`ALIYUN::VPC::EIP`）。`CancelOnDelete` 默认 `true`，删除该资源时取消订单、已支付订单忽略；希望删栈保留订单时显式设 `false`，且官方约束不支持以 RAM 用户（子账号）取消订单。该资源没有 `Fn::GetAtt` 输出属性，后续输出与依赖引用使用 `Ref` 或 `DependsOn`。

删除行为取舍（含 RAM 用户限制）、输出引用与资源包衔接的最小片段见专题[等待订单就绪](knowledge://clouds/aliyun/products/bss/wait-order.md)；完整属性与输出定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bss-waitorder#concept-187876)。

## 两类资源的衔接

同栈购买资源包并要求后续步骤在订单就绪后继续时：`ALIYUN::BSS::ResourcePackage` 产生订单 → 其 `OrderId` 输出填入 `ALIYUN::BSS::WaitOrder` 的 `OrderIds` → 后续资源或输出通过引用 WaitOrder 建立依赖。WaitOrder 不产生新订单，只等待既有订单，不能反过来当作购买资源使用。

## 关键边界

- 创建 ResourcePackage 即真实扣费。本页与专题只覆盖产品判断与模板结构，不代表商品库存、价格、账号权限或部署健康已验证；实际订购、抵扣与生效以订单和账单为准。
- 属性名、类型、必填性、取值枚举或输出未确认时，查目标官方 ROS schema（`GetResourceType` 或官方资源文档）；约束证据不全时保留待确认，不据摘录推断缺失细节，也不按 BSS OpenAPI/SDK 参数名推断 ROS 属性层级。
- `GetResourceType` 等元数据查询可能临时不可用。这属于暂时故障，不能据此判断类型不存在或不受支持；改用同一类型的官方 ROS 资源文档页（本页各资源已给出链接）核对属性、约束与返回值。官方文档页也可能因网络解析等原因暂时不可达，此时同样不能推断类型或约束不存在：先使用本参考与专题中已按官方定义核对并注明来源的事实作答，仍未核实的具体取值或约束保持待确认，不按印象补写。
- 各资源的约束只适用于对应类型，不据此删除或改写栈内其他资源。
