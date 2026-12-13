# 计费、购买时长与续费

本页覆盖 `ALIYUN::ECD::Desktops` 的计费相关配置，完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-desktops)。

## 按量付费还是包年包月

- `ChargeType` 默认 `PostPaid`（按量付费），适合短期、弹性使用；`PrePaid`（包年包月）适合长期固定桌面，需一并确定购买时长。
- schema `AllowedValues` 除规范值外还接受 `PayAsYouGo`、`PayOnDemand`、`Subscription` 等别名与大小写写法（常见示例，完整列表见官方 schema），建议统一写 `PostPaid` / `PrePaid`。

## 包年包月的购买时长

- `ChargeType=PrePaid` 时 `Period` 才生效，且为必选值（官方资源文档原文）；漏写会校验失败。
- `Period` 的 schema `AllowedValues` 为 1、2、3、4、5、6、12、24、36、48、60，不要取列表之外的时长，也不要按「任意月数」填写。
- 时长单位由 `PeriodUnit` 指定：`Month`（默认）或 `Year`，schema `AllowedValues` 亦接受小写 `month`、`year`；按年购买须显式写出 `PeriodUnit`，`Period` 须与单位匹配。

## 支付与续费

- `AutoRenew`：自动续费，官方明确仅当 `ChargeType=PrePaid` 时才生效。
- `AutoPay`：是否自动支付；开启时须确保账号满足官方文档所述支付条件（取值说明在离线摘录中不完整，生效条件与账户要求以官方资源文档为准）。
- 桌面与订单标识通过 Desktops 的输出获取，见[创建与分配云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)。

## 易错边界

- 按量付费桌面不需要 `Period`、`AutoRenew`，为 `PostPaid` 填写这些订阅属性不会生效。
- `Period` 只能取官方枚举中的档位，且须与 `PeriodUnit` 匹配；时长档位与单位组合不成立时先核对官方 schema，不要自行推断可购买时长。
- 计费字段只影响购买与订单，不改变套餐的规格、镜像与磁盘配置；套餐侧决策见[选择与创建桌面套餐](knowledge://clouds/aliyun/products/ecd/bundle-design.md)。
