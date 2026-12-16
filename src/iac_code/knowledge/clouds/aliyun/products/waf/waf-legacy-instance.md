# 旧版 WAF 实例模板维护（ALIYUN::WAF::Instance）

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页仅适用于维护或核对存量旧版 WAF 模板。WAF 2.0 已于 2022-10-31 公测结束后停止新购（[官方公告](https://help.aliyun.com/zh/waf/web-application-firewall-3-0/product-overview/waf-3-0-released-and-waf-2-0-end-of-sale)），实际新购需求使用 `ALIYUN::WAF3::Instance`，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。ROS 资源仍描述创建操作，不代表旧版产品恢复销售。

## 与 WAF 3.0 的关系

同一阿里云账号 ID 下 WAF 2.0 与 3.0 不能共存；存量 2.0 实例可继续使用、续费或升级规格，并可通过官方自助升级工具升级到 3.0（同上公告）。仍有 2.0 实例的账号计划新建 WAF3 实例时，先处理旧实例的升级或迁移，再声明 `ALIYUN::WAF3::Instance`。

## 存量预付费套餐代码识别

仅在处理存量 WAF 2.0 预付费模板时识别套餐，核对顺序是：先以资源的 `Type` 确认为 `ALIYUN::WAF::Instance`，再确认 `SubscriptionType` 为 `Subscription`，最后完整匹配 `PackageCode`；不要先按代码中的数字判断产品代际。依据[旧版实例官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance)，`PackageCode` 是必填 string，代码与档位的对应关系为：

- `version_basic_advanced` → 基础进阶版。
- `version_3` → 高级版。
- `version_4` → 企业版。
- `version_5` → 旗舰版。
- `version_exclusive_cluster` → 独享版。

必须匹配完整代码。`version_3` 中的 `3` 不表示 WAF 3.0，它仍是 WAF 2.0 的高级版套餐代码，不能套用到 `ALIYUN::WAF3::Instance` 的 `WafVersion`。上述对照只服务于存量旧版预付费模板的套餐识别与核对，不能据代码推断当前可购状态、防护能力或免费额度，也不据此推衍各档位的 QPS、域名等额度或新的升级、迁移方案。

旧版的 `SubscriptionType` 仅支持 `Subscription`（预付费），不是 WAF3 的 `PayType`，不能改成 `PayAsYouGo`。`Period` 与 `RenewPeriod` 均为 string，单位为月；`RenewalStatus` 取 `AutoRenewal` 或 `ManualRenewal`（默认值），设为 `AutoRenewal` 时必须指定 `RenewPeriod`。

## 属性体系与资源依赖

属性类型、完整约束与官方示例见同一[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)；本页只保留会影响存量选型、配置和核对的条件：

- 必填属性为 10 个 string 型套餐/规格参数，均位于 `Properties` 顶层：`BigScreen`、`ExclusiveIpPackage`、`ExtBandwidth`、`ExtDomainPackage`、`LogStorage`、`LogTime`、`PackageCode`、`PrefessionalService`、`SubscriptionType`、`WafLog`。
- `PrefessionalService` 是官方原文拼写（不是 `ProfessionalService`），属性名必须逐字与 schema 一致，不得自行「更正」。
- 可选属性为 string 型的 `Period`、`RenewPeriod`、`RenewalStatus`。官方属性表将上述属性均标为不允许更新，维护既有栈时不要假设可以原地修改。
- `LogStorage` 的取值为 `3`、`5`、`10`、`20`、`50`、`100`，单位 TiB；`LogTime` 取 `180` 或 `360`，单位天。其他规格的范围按官方资源文档核对，不用套餐代码反推。
- 官方旧版资源文档注明支持地域为华东 1（杭州）`cn-hangzhou`。这是服务支持范围，不是给该资源添加 `Region` 属性；不得套用 WAF3 的地域分组属性。

## 存量模板的输入核对

- 外部输入先遵循调用方对 `ALIYUN::WAF::Instance` 的显式绑定：已指定资源逻辑 ID 时，按“逻辑 ID + 属性原名”派生的参数名、`Properties` 中的 `Ref` 和下游 `Fn::GetAtt` 都必须以这个实际逻辑 ID 为基准；不要按产品名或类型短名自造另一个 ID，也不要只改 `Resources` 键而遗漏参数或输出引用。未显式指定参数名时，再按调用方命名规则从本资源属性原名派生。逐项核对参数类型和下游引用均对应该资源的属性，不得复用 `ALIYUN::WAF3::Instance` 的输入。无法确认的取值、默认值或更新行为，以官方资源文档或 ROS `GetResourceType`（`ResourceType` 传完整类型名）为准，不猜测。
- 上述套餐对照和取值说明用于存量识别与产品输入核对，不自动构成模板 `Parameters` 中的 `AllowedValues`。仅当调用方明确要求声明该项离散约束时才添加，值应来自其明确要求或所选资源 schema 的实际定义；例如明确要求限制 `PackageCode` 时，使用上述五个完整代码，而不是中文档位或 WAF3 的 `WafVersion`。调用方要求仅使用指定字段时，不得以文档存在取值说明为由自行增加 `AllowedValues`；范围、单位和默认值也不能转换为离散枚举。
- “无默认值的必填参数”通过不声明 `Default` 实现：调用方未传值且无默认值时，ROS 会报错。`Required` 仅控制前端是否显示必填，不参与参数验证（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)），不能用它代替无 `Default` 的约束。调用方要求仅使用指定字段时，不额外添加 `Required` 等界面提示字段；逐参数核对 `Type`、命名以及明确要求的 `AllowedValues`、`NoEcho`，避免把界面效果误当作输入校验。

## 输出属性

`EndDate`、`InDebt`、`InstanceId`、`RemainDay`、`SubscriptionType`、`Trial` 均通过 `Fn::GetAtt` 从已声明的实例逻辑 ID 获取，其中 `SubscriptionType` 既是必填输入也是返回值。需要实例 ID 时读取 `InstanceId`，不要直接 `Ref` 资源，也不要把只读查询接口支持的其他返回项当成本资源输出。

## 跨版本同名字段差异（易错）

- `LogStorage`：本资源为必填 string，按上述离散取值以 TiB 计；WAF3 为可选 integer（3–150，单位 TB）。类型、必填性及取值体系均不得跨版本混用。
- `Period`：本资源为可选 string，单位为月；WAF3 为可选 integer，合法值随 `PeriodUnit` 变化，见[WAF 3.0 实例购买与计费选择](knowledge://clouds/aliyun/products/waf/waf-instance-purchase.md)。
- 属性体系不可互通：不得把 `PackageCode`、`BigScreen`、`SubscriptionType`、`RenewPeriod`、`RenewalStatus` 等旧版属性写入 `ALIYUN::WAF3::Instance`，也不得把 `PayType`、`Region`、`WafVersion`、`AutoRenew` 等 WAF3 属性写入本资源。`RenewalStatus` 与 `AutoRenew` 不是可互换的同义字段。
