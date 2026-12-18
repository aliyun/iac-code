# EIP 费用估算

## 独立 EIP 的带宽参数

独立 EIP（含 BGP_PRO 精品线路）后付费按流量为 1–200 Mbps，后付费按固定带宽为 1–500 Mbps。

先核对地域和线路支持的付费组合，再按 `InstanceChargeType` 与 `InternetChargeType` 选择 `Bandwidth` 的范围。

- 后付费（ROS 默认 `Postpaid`）的 `PayByTraffic` 设置的是带宽峰值，`PayByBandwidth` 设置的是计费带宽。
- 预付费仅适用于支持该方式的地域和线路，按固定带宽计费，范围为 1–1000 Mbps。不要把预付费上限或共享带宽规格用于后付费独立 EIP。
- ROS 模板固定计费方式时，在实际传给资源的带宽参数上设置 `MinValue`、`MaxValue` 和范围内的默认值。允许切换计费方式时，分别约束每种组合。仅验证默认值不能限制后续输入。

参考 [AllocateEipAddress 的带宽限制](https://help.aliyun.com/zh/eip/developer-reference/api-vpc-2016-04-28-allocateeipaddress-eips) 和 [ROS EIP 属性](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eip)。

## EIP 费用估算

- 公网网络费按流量或固定带宽计费，IP 保有费作为固定费用列出；BGP EIP 直接绑定专有网络 ECS/ECI 且主账号 EIP 配额 ≤2000 时免保有费，须注明免收条件。流量由 CDT 结算时按 CDT 规则估算。
- 按需通过 `aliyun_api` 调用 `BssOpenApi`（`2017-12-14`）的 `DescribePricingModule` → `GetPayAsYouGoPrice`；传 `ProductCode: eip`、`ProductType: ""`（不可省略）、`SubscriptionType: PayAsYouGo`，按返回的模块配置和目标地域的定价编码组装询价参数。
- 采用返回模块的 **`CostAfterDiscount`（优惠价）**，`OriginalCost`（原价）单列参考；`InvoiceDiscount` 是折扣金额，不是应付价。核对小时、天、GB 等单位，不混加不同单位的金额，也不因 `UnitPrice: 0` 就判为免费。

详细参数与计费条件参考：[后付费询价](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-getpayasyougoprice)、[EIP 计费规则](https://help.aliyun.com/zh/eip/pay-as-you-go/)。
