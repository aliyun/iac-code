# 实例创建前计费与续费参数自检与排查

返回产品入口：[云数据库Memcache版](knowledge://clouds/aliyun/products/memcache/memcache.md)。实例与白名单的选型与配置要点见[实例与白名单创建配置要点](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)。

## 何时使用

新建或修改 `ALIYUN::Memcache::Instance` 模板、提交创建之前，对计费与续费参数做一次联动自检。典型高风险操作：照搬预付费（`PrePaid`）示例改成按量付费（`PostPaid`）模板，只改或删掉 `ChargeType` 而不清理订阅属性；或开启自动续费后直接提交，漏填续费周期。`ChargeType`、`Period`、`AutoRenew`、`AutoRenewPeriod` 在官方属性表中「允许更新」均为「否」，创建后无法通过模板更新修改这些属性来补救，必须在创建前定妥。

## 联动约束、默认值与取值范围

依据官方资源文档 [ALIYUN::Memcache::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-memcache-instance#concept-2487539)：

- `ChargeType`（string）：付费类型，取值 `PrePaid`（预付费/包年包月）、`PostPaid`（按量付费），**默认 `PostPaid`**；不写即按量付费。它决定 `Period` 是否必填。
- `Period`（string）：付费周期，单位月，官方文档取值 **1~9、12、24、36**。`ChargeType` 为 `PrePaid` 时**必选**；`ChargeType` 为 `PostPaid` 时**不支持指定**该参数。
- `AutoRenew`（string）：是否开启自动续费，取值 `"true"`/`"false"`，**默认 `"false"`**。
- `AutoRenewPeriod`（string）：自动续费周期，单位月，取值 **1、2、3、6、12**；`AutoRenew` 为 `true` 时**必选**。

易错点与版本差异：

- 类型：四个属性在 Schema 中均为 string，取值写 `"true"`、`"1"` 这类字符串，不要写成布尔或整数。
- `Period` 枚举差异：官方文档枚举为 1~9、12、24、36；`GetResourceType` 属性摘要另见 60 且句段截断。以官方文档为准，确有长周期需求时先查目标环境 Schema 确认，不把摘录当作完整校验白名单。
- `ChargeType` 的 Schema `AllowedValues` 完整原文：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。文档枚举为 `PrePaid`/`PostPaid`，优先使用文档枚举值；判定计费分支时把 Schema 认可的别名归入对应分支，联动按付费语义而不是字面匹配。
- 优惠相关：`AutoUseCoupon` 默认 `false`；`CouponNo` 的默认值在中文文档与英文摘要中写法不同，需要时查官方定义，不主动补默认值。

## 误配 → 症状 → 修正

症状仅按官方必填与取值约束表述，不预设云端具体报错文案。

1. **预付费缺 `Period`**
   - 判定：`Properties.ChargeType` 为 `PrePaid`（或引用取值为 Schema 认可的预付费别名），但未声明 `Period`。
   - 症状：违反官方条件必填约束——`ChargeType` 为 `PrePaid` 时 `Period` 为必选参数，创建参数不完整。
   - 修正：补写 `Period`，按文档取值 1~9、12、24、36（月，字符串）；购买时长由调用方决定，未确定时先问清，不要默认填 1。若业务其实按量，则把 `ChargeType` 改为 `PostPaid`，并删掉从预付费示例带来的订阅相关属性。
2. **按量付费误带 `Period`**（常见于照搬预付费示例后只改或删掉 `ChargeType`）
   - 判定：`ChargeType` 显式为 `PostPaid`，或省略（默认即 `PostPaid`），却仍声明 `Period`。
   - 症状：官方明确 `ChargeType` 为 `PostPaid` 时不支持指定 `Period`，残留的订阅属性与付费类型矛盾，属无效属性组合。
   - 修正：删除 `Period`；逐项核对其他订阅相关残留（如是否仍要开启 `AutoRenew`、`AutoRenewPeriod`），按调用方实际计费意图取舍后再提交，不默认保留示例值。确需预付费则把 `ChargeType` 改为 `PrePaid` 并保留合法 `Period`。
3. **开启自动续费但缺续费周期**
   - 判定：`AutoRenew` 为 `"true"`，但未声明 `AutoRenewPeriod`。
   - 症状：违反官方条件必填约束——`AutoRenew` 为 `true` 时 `AutoRenewPeriod` 为必选参数，续费开关与周期不成对。
   - 修正：补写 `AutoRenewPeriod`，取值 1、2、3、6、12（月，字符串）；若实际不需要自动续费，改为不声明 `AutoRenew`（默认 `false`）或显式写 `"false"`，并删除 `AutoRenewPeriod`。

## 创建前自检顺序

1. 先定 `ChargeType`：不写即 `PostPaid`；业务明确要求某计费方式时显式写入对应值，即使与默认值相同，避免歧义。
2. 按分支核对联动：`PrePaid` → 必有合法 `Period`；`PostPaid`（含缺省）→ 必无 `Period`。
3. 核对续费：`AutoRenew` 为 `"true"` → 必有合法 `AutoRenewPeriod`；否则保持默认 `false`。自动续费只在调用方要求时开启，并同步补齐续费周期。
4. 检查四项的 JSON 类型均为字符串，且取值已定妥：均不允许更新，创建后不能靠修改这些属性补救；改写他人示例时逐项核对，不只改 `ChargeType` 一处。若把这些值提升为模板参数，参数类型仍按资源定义确定（四项均为 string，月数不是 integer），规则见[实例与白名单创建配置要点](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)。
5. 这些联动是否被 ROS 离线模板校验强制尚未验证，`ValidateTemplate` 通过不等于组合合法，静态自检不能省略。
6. 取值或联动疑似版本差异时，按主入口的字段核对入口用 `GetResourceType` 核对目标环境 Schema；仍无法确认就标注未确认与查询目标，不写未核实值。

## 易错边界

- 这组属性不允许更新，创建前定妥；官方标注可更新的是 `InstanceName`、`BackupPolicy` 等属性，不要把计费开关当成可后续调整的选项。
- 官方摘录未说明自动续费适用的计费方式；按量付费与自动续费的组合是否有效，以官方文档核对后再落笔，不作推断。
- 「包年包月 N 个月」要同时落到 `ChargeType` 与 `Period`，只写 `Period` 不构成预付费。
- 删掉 `ChargeType` 不等于保持原计费方式：缺省即 `PostPaid`，把预付费示例中的 `ChargeType` 删除会静默改成按量付费，并使残留的 `Period` 成为不支持指定的属性；改计费方式要显式写值，再按分支清理或补齐联动属性。
- 官方只规定 `AutoRenew` 为 `true` 时 `AutoRenewPeriod` 必选，未说明取 `false` 或缺省时能否携带续费周期；关闭自动续费时一并移除 `AutoRenewPeriod` 是保守做法，不据此断言云端一定拒绝该组合。
- 计费与续费属性只属于 `ALIYUN::Memcache::Instance`，不要写进 `ALIYUN::Memcache::Whitelist`，白名单只接受实例 ID 与分组相关属性，见[实例与白名单创建配置要点](knowledge://clouds/aliyun/products/memcache/instance-whitelist-setup.md)。
