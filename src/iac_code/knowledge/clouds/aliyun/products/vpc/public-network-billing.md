# EIP 费用估算

[返回专有网络 VPC 入口](knowledge://clouds/aliyun/products/vpc/vpc.md)

## 何时采用

在公网 NAT、EIP 绑定或 ECS/ECI 公网接入方案定稿前，用目标地域和实际计费方式估算成本。公网网络费按流量或固定带宽计费，IP 保有费作为独立费用列出；流量由 CDT 结算时按 CDT 规则估算，不能与 EIP 流量费重复相加。[EIP 计费规则](https://help.aliyun.com/zh/eip/pay-as-you-go/)

BGP EIP 直接绑定专有网络类型 ECS/ECI，且主账号可保有的 EIP 数量配额不超过 2000 时，符合免收 IP 保有费的条件之一；这里看的是配额而非实际持有量。该条件不能推广到 NAT 网关等其他绑定场景，完整免收和收费条件以[EIP 计费规则](https://help.aliyun.com/zh/eip/pay-as-you-go/)为准。

## 按需询价顺序

需要实时后付费价格时，通过 `aliyun_api` 调用 `BssOpenApi`（`2017-12-14`）：

1. 调用 `DescribePricingModule`，取得返回的模块配置和目标地域定价编码。
2. 按模块组装参数后调用 `GetPayAsYouGoPrice`，传入 `ProductCode: eip`、`ProductType: ""`（不可省略）、`SubscriptionType: PayAsYouGo`。
3. 将返回的 **`CostAfterDiscount`（优惠价）**作为折后价格，`OriginalCost`（原价）单列参考；`InvoiceDiscount` 是折扣金额，不是应付价。

接口字段和完整请求条件见[后付费询价](https://help.aliyun.com/zh/user-center/developer-reference/api-bssopenapi-2017-12-14-getpayasyougoprice)。

## 易错边界

- 核对小时、天、GB 等单位，不混加不同单位的金额，也不直接比较不同结算周期的价格。
- 不因 `UnitPrice: 0` 就判定整个方案免费；仍需检查其他计费模块、保有费免收条件和实际结算规则。
- 查询失败或返回模块不完整时保留这一未知项，核对地域、定价编码和请求参数，不用零价替代缺失报价。
