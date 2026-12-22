# EIP 费用估算

## 独立 EIP 的带宽参数

独立 EIP（含 BGP_PRO 精品线路）后付费按流量为 1–200 Mbps，后付费按固定带宽为 1–500 Mbps。

先核对地域和线路支持的付费组合，再按 `InstanceChargeType` 与 `InternetChargeType` 选择 `Bandwidth` 的范围。

- 后付费（ROS 默认 `Postpaid`）的 `PayByTraffic` 设置的是带宽峰值，`PayByBandwidth` 设置的是计费带宽。
- 预付费仅适用于支持该方式的地域和线路，按固定带宽计费，范围为 1–1000 Mbps。不要把预付费上限或共享带宽规格用于后付费独立 EIP。
- ROS 模板固定计费方式时，在实际传给资源的带宽参数上设置 `MinValue`、`MaxValue` 和范围内的默认值。允许切换计费方式时，分别约束每种组合。仅验证默认值不能限制后续输入。

参考 [AllocateEipAddress 的带宽限制](https://help.aliyun.com/zh/eip/developer-reference/api-vpc-2016-04-28-allocateeipaddress-eips) 和 [ROS EIP 属性](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vpc-eip)。

## 停机、解绑与释放

按量 ECS 直绑独立按量 EIP 时，分别判断实例、地址和云盘是否仍在计费。

- [临时停机](https://help.aliyun.com/zh/ecs/user-guide/economical-mode)后，普通停机仍收算力费，成功进入节省停机才停收算力费。两种方式都保留云盘和 EIP，云盘继续收费，EIP 按原绑定状态和计费方式结算。
- [只释放 ECS](https://help.aliyun.com/zh/ecs/user-guide/release-an-instance) 时，实例固定公网 IP 随实例释放，独立 EIP 默认只解绑。闲置的按量 EIP 会产生 IP 保有费，不再享受直绑免收。设置为保留的数据盘也继续收费。
- [解绑并释放 EIP](https://help.aliyun.com/zh/ecs/user-guide/associate-or-disassociate-an-eip) 只停止该地址计费，仍在运行的 ECS 和云盘继续收费。仅解绑会保留地址。

整套停用前先确认数据和公网地址是否要保留，再按实际删除策略逐项核对实例、EIP、云盘和快照等剩余费用。释放其中一项不能保证整套停费。

## EIP 费用估算

- 公网网络费按流量或固定带宽计费，IP 保有费作为固定费用列出；BGP EIP 直接绑定专有网络 ECS/ECI 且主账号 EIP 配额 ≤2000 时免保有费，须注明免收条件。流量由 CDT 结算时按 CDT 规则估算。
- 按需通过 `aliyun_api` 调用 `BssOpenApi`（`2017-12-14`）的 `DescribePricingModule` → `GetPayAsYouGoPrice`；传 `ProductCode: eip`、`ProductType: ""`（不可省略）、`SubscriptionType: PayAsYouGo`，按返回的模块配置和目标地域的定价编码组装询价参数。
- 采用返回模块的 **`CostAfterDiscount`（优惠价）**，`OriginalCost`（原价）单列参考；`InvoiceDiscount` 是折扣金额，不是应付价。核对小时、天、GB 等单位，不混加不同单位的金额，也不因 `UnitPrice: 0` 就判为免费。

详细参数与计费条件参考：[后付费询价](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-getpayasyougoprice)、[EIP 计费规则](https://help.aliyun.com/zh/eip/pay-as-you-go/)。
