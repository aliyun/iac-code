# 非按量付费需求的新建适用性闸门（ALIYUN::SearchEngine::Instance）

返回[产品入口](knowledge://clouds/aliyun/products/searchengine/searchengine.md)。本页只在一种情形下读：要用 ROS 栈新建开放搜索向量检索版/召回引擎版实例，但采购、预算或成本制度要求非按量付费（预付费、包年包月、订阅等），需在创建定稿前判断该新建路径的计费前提是否满足。调用方已接受按量付费、未提计费偏好，或仅询问计费方式而未要求非按量付费时，都不触发本闸门：按官方后付费取值 `Postpay` 与入口、[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)直接定稿，不为计费偏好额外查证、暂停或改道。本页不重复必填属性表与容量示例。

## 官方证据与计费前提

- [官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-searchengine-instance#concept-af82769)把 `ChargeType` 标为必填、允许更新：否，属性表取值仅列 `Postpay`（后付费/按量付费）。
- ROS `GetResourceType` 的 `AllowedValues` 全是同一后付费模式的同义写法（清单见[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)「计费方式」），不含预付费模式；`PREPAY`、`Prepaid`、`Subscription` 等预付费写法不在官方取值中。
- 因此该 ROS 新建路径的计费前提是**调用方接受按量付费**：`ChargeType` 必填且只能取官方后付费写法，新建本身满足不了非按量付费要求。
- 证据边界：以上只覆盖该 ROS 类型的官方取值，不等于断言产品侧绝无其他购买方式，也不能反推 ROS 可创建预付费实例。产品侧是否存在受支持的非按量付费购买通道属未核实项，按下文改道核实，不在模板或正文推断。

## 创建前判定与处置

1. **接受按量付费**：计费前提满足，`ChargeType` 用 `Postpay`，按入口的十项必填属性与[新建实例](knowledge://clouds/aliyun/products/searchengine/create-instance.md)、[容量归位与定稿](knowledge://clouds/aliyun/products/searchengine/create-capacity-finalization.md)继续创建定稿，本页到此结束；写法被拒属另一类问题，按「计费方式」核对同义写法。
2. **坚持非按量付费**：计费前提未满足，**暂停该栈新建方案**——不定稿 `ChargeType`、不提交创建、不把新建模板当交付定稿，也不擅自改成按量付费；把「官方取值仅 `Postpay`，该新建路径无法满足非按量付费」如实交回调用方。
3. **改道核实产品侧购买方式**：查 [OpenSearch 产品文档](https://help.aliyun.com/zh/open-search/) 的购买/计费说明或提交工单，确认本产品该版本是否有受支持的非按量付费购买通道及其与栈管理的关系；查证顺序与停止边界按[资源资料核对](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)，未核实前不承诺任何预付费路径。
4. **核实后交回决策**：确认存在受支持通道，那是 ROS 新建之外的采购路径，由调用方决定是否产品侧购买后按入口复用分支（`DATASOURCE::SearchEngine::Instances` 查询＋[复用适用性判断](knowledge://clouds/aliyun/products/searchengine/reuse-instance-check.md)）接入；确认不支持或查不到，则如实说明只能在按量付费新建与放弃该方案之间选择，交回调用方决策，未决前保持暂停。

## 不得采用的补救

- **臆造预付费取值**：把其他产品的 `PrePaid`/`Prepaid`/`Subscription` 等写法填进 `ChargeType`，或把 schema 的多个后付费同义写法误读成含预付费的枚举，都会被取值校验拒绝；取值限制只写已核实值，不换值试错探测。
- **删除或留空必填的 `ChargeType`**：官方把 `ChargeType` 标为必填，省略该属性会让模板缺必填项；写空串或占位值同样表达不了非按量付费，也不在官方取值内。计费前提未满足时按上文暂停并交回调用方，不靠改写属性的存在性或留空绕过。
- **建成后原地改计费**：十项创建属性均不允许更新（见入口），不存在「先按量建成、再原地改预付费」；既有实例改计费走[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/searchengine/migrate-instance-config.md)，其新建路径用的仍是本资源类型、实例仍为 `Postpay`，且并行期双份成本，满足不了非按量付费要求。
- **靠重试满足计费前提**：这是需求与路径的适用性冲突，不是执行期故障或可修正的取值违例；重复提交、换写法重试、循环重建都不产生非按量付费实例。后付费写法写错被拒才按[实例创建失败分诊](knowledge://clouds/aliyun/products/searchengine/create-instance-failure-triage.md)修正取值后重试。
- **把查询/复用当预付费新建**：`DATASOURCE::SearchEngine::Instances` 只读、不创建实例；复用目标为 `Postpay` 而调用方坚持非按量付费时，改走新建同样不满足前提，按本页暂停核实，不在复用与新建之间循环改道。

## 查证边界

产品侧购买方式属未核实项，按[资源资料核对与未核实项处理](knowledge://clouds/aliyun/products/searchengine/verify-resource-evidence.md)的顺序与停止边界查证：域名解析失败等通道故障不使「ROS 新建仅按量付费」这一已核实事实失效，也不证明产品侧支持或不支持预付费；已核实项照用，未核实项标记并暂停，不循环重试。
