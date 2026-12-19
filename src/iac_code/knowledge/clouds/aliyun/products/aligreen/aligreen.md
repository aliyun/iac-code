# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容，覆盖图、文、音、视、文档等多模态审核与防护，包括内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等检测能力。用 ROS 编排本产品时，管理审核业务场景以及审计回调、审核结果回调。查阅时按资源类型定位，只读取实际涉及资源的专题，未涉及的不展开；字段或版本存疑时再查核实专题，不必遍历全部页面。

## 资源与核心选型

### ALIYUN::Aligreen::BizType：审核业务场景

`ALIYUN::Aligreen::BizType` 创建客户自定义的内容审核业务场景，让审核策略按业务场景区分（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。

- 选型：需要按业务场景区分审核策略时才创建；云端已有场景可直接沿用场景名称，不重复声明本资源。
- 变更：仅 `Description` 可原地更新；名称、模板开关、行业分类或导入来源变化须新建目标场景并切换引用；切换与部署后验证完成前，旧场景及未请求配置保持原样。
- 命名、导入、输入输出与逐项变更见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)和[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

### ALIYUN::Aligreen::AuditCallback：审计回调

`ALIYUN::Aligreen::AuditCallback` 创建审计回调，把机器审计或自助审计的审计结果推送到 `Url` 指定的业务服务地址（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）。它与 `ALIYUN::Aligreen::Callback` 是两类独立回调规则，不互相替代。

- 选型：需要把审计结果主动推送给业务系统处置时才创建；业务侧只同步查询审计结果且不需要推送的，无需本资源。
- 创建配置：五项属性必填；完整枚举、数量约束、输入绑定与输出见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。本资源 `CryptType`（`SHA256`/`SM3`）与 `ALIYUN::Aligreen::Callback` 的算法定义不互套。
- 名称约束判定：`AuditCallbackName` 必填，长度与字符集限制未核实（官方约束列为「无」）；名称含连字符、空格或超过 20 字符，都不构成缩短名称、替换字符或新建切换的依据。新建按调用方给定名称原样接入，不为这条未核实限制额外查证；实际校验以官方资料为准，官方资料或部署实际返回名称校验失败时再按其约束调整。
- 变更判定：名称不可更新是已核实约束，与上一条的「无依据限制」分开看；确需改名（含改名的混合请求）按新建目标回调并切换引用，切换与部署后验证完成前保留旧回调及未请求配置，仅 `Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions` 变化时原地更新。判定细节与保护顺序见上述专题。

### ALIYUN::Aligreen::Callback：审核结果回调

`ALIYUN::Aligreen::Callback` 配置审核结果的消息通知，把机器审核或自助审核的结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。

- 选型：需要把审核结果主动推送给业务系统处置时才创建；业务侧只同步调用审核接口取结果的，无需回调资源。
- 创建命名、通知范围、数组约束、算法口径、参数与输出见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。
- 已上线调整：仅签名算法 `CryptType` 不可更新，切换算法按新建回调并切换接收方处理；其余配置可原地更新。通知异常先核对 `CallbackTypes` 与 `CallbackSuggestions` 覆盖范围，再区分联调与验签；详见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

## 资源依赖与通用边界

- 各 ROS 资源属性直接位于 `Resources.<逻辑ID>.Properties`，无嵌套配置对象，不要凭 API/SDK 参数名推断层级；三类资源互无属性级强制依赖，可同栈并列声明或拆分到不同栈，不要虚构绑定字段。
- 已核实且无版本或口径冲突的字段直接采用，不重复外部查询；字段缺失、摘录截断、枚举不完整或口径冲突时，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)核对 `GetResourceType` 与官方资源 schema；临时故障按该专题处理后回退离线口径，无依据时保留未确认项。
- 离线核对只确认模板与文档口径；云端部署、权限、通知投递、接收联调与验签属部署后验证，须在业务侧实测确认。
