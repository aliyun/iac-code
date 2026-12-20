# 旧版 WAF 日志保留时长迁移核对

返回 [Web应用防火墙（WAF）产品入口](knowledge://clouds/aliyun/products/waf/waf.md)。

本页适用于存量 `ALIYUN::WAF::Instance`（WAF 2.0）模板把日志存储时长 `LogTime` 设为 `180` 或 `360` 天，迁移到 WAF 3.0 时决定如何延续该保留要求；只覆盖 Instance 配置迁移与既有资源保护，不覆盖日志导出或合规取证流程。旧版模板维护与代际边界见[旧版 WAF 实例模板维护](knowledge://clouds/aliyun/products/waf/waf-legacy-instance.md)（下称旧版专题）；WAF3 日志容量见[WAF 3.0 防护模块与容量扩展](knowledge://clouds/aliyun/products/waf/waf-protection-capacity.md)，按域名采集见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)。

## 何时采用与官方边界

- 已确认模板 `Type` 为 `ALIYUN::WAF::Instance`，其 `LogTime` 为必填 string，官方仅列 `180`、`360` 两个取值，单位天，且标注不允许更新（[旧版官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf-instance#concept-1952063)）。
- 业务要求迁移到 WAF 3.0 后继续满足该保留时长。本页处理跨代迁移决策，不是旧模板原地调整：受官方不可更新约束，改旧模板、改字段名或重试都不能在存量实例上原地调整保留时长；模板中的旧值只是购买时声明，也不能当作 WAF 3.0 自动继承的保留承诺。

## 保留、容量、采集分开判断

- 保留时长：旧版 `LogTime`（`180`/`360` 天）。现有证据未确认目标版保留能力与历史日志迁移结果，也不据属性摘录未列该字段推断产品不支持，未核实前不给达标结论。
- 容量：旧版 `LogStorage` 为必填 string（`3`/`5`/`10`/`20`/`50`/`100` TiB），WAF3 `LogStorage` 为可选 integer（3–150 TB）；容量充足不等于保留时长达标。
- 实例级开关：旧版 `WafLog`、WAF3 `LogService` 只表达日志服务是否启用；开启不等于保留时长达标，也不等于每个域名已采集。
- 按域名采集：`ALIYUN::WAF::LogServiceEnable` 为已接入域名开启采集，前置依赖与输入输出见日志采集专题；采集开启同样不等于保留时长达标。

## 迁移前核对顺序

未完成核对前保留既有 WAF 2.0 实例、域名接入与防护：不释放、不删栈、不先把流量切离 WAF；同账号两代实例不能共存，升级或迁移顺序见旧版专题「与 WAF 3.0 的关系」。

1. 核对实际实例：以 WAF 控制台实例信息与日志设置核实存量实例实际的保留时长、容量与采集状态；模板中的 `LogTime`、`LogStorage`、`WafLog` 是购买时声明，不等于实例当前状态，本资源 `Fn::GetAtt` 输出也不含日志状态。
2. 核对业务保留要求：确认业务实际需要的保留天数（是否仍为 180/360 或另有合规要求），以及历史日志是否须继续可查。
3. 核对目标版当前配置：查 WAF 3.0 目标实例或方案的当前日志保留配置与可配置范围。所引 WAF3 官方摘录仅见 `LogService`、`LogStorage` 等日志属性，未见保留时长属性；目标版保留能力与历史日志是否随迁移保留均未确认，不推断。未核实项用 WAF3 控制台日志设置、[WAF3 官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-waf3-instance)、WAF 官方日志文档、官方支持或 ROS `GetResourceType`（`ResourceType` 传 `ALIYUN::WAF3::Instance`）核对。
4. 均确认后再规划迁移与实例处置：涉及承载生产域名的栈更新、移除资源或删栈，先按[WAF 3.0 实例复用与栈生命周期](knowledge://clouds/aliyun/products/waf/waf-instance-reuse.md)「保护生产实例」用更改集预览确认实例资源动作；换实例后按域名采集与实例 ID 引用需重建并核对，切换顺序见[按域名开启 WAF 日志采集](knowledge://clouds/aliyun/products/waf/waf-domain-logging.md)顶部「最短决策序」。

## 易错边界

- 把容量 `LogStorage`、实例开关 `WafLog`/`LogService` 或按域名采集当作保留时长已满足；四类语义互不替代，见「保留、容量、采集分开判断」。
- 认为改旧模板 `LogTime` 可原地调整保留时长：官方取值仅 `180`/`360` 且不允许更新。
- 把旧值当 WAF3 自动继承的保留承诺，或据官方自助升级工具存在推断历史日志迁移结果：均未核实。
- 未核对实际实例与目标版配置就释放或替换存量实例，导致保留要求或历史日志不可追溯。
- 迁移前后照搬另一代属性：不要把旧版 `LogTime`、`WafLog` 写入 `ALIYUN::WAF3::Instance`，也不要反向套用 `LogService`；未在摘录中列出的字段以各自官方资源文档或 ROS `GetResourceType` 核对，不据摘录推断完整属性集。
