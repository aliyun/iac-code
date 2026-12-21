# 内容安全 Aligreen

内容安全（Aligreen，产品线现为 [AI 安全护栏](https://help.aliyun.com/zh/product/28415.html)）面向 AI 应用与 UGC 内容，覆盖图、文、音、视、文档等多模态审核与防护（内容审核、提示词攻击、敏感数据、模型幻觉、AI 鉴别等）。用 ROS 编排本产品时管理审核业务场景、文本库与两类回调；按资源类型进入对应专题，获取创建、变更与排查细节。

## 资源与核心选型

### ALIYUN::Aligreen::BizType：审核业务场景

`ALIYUN::Aligreen::BizType` 创建自定义内容审核业务场景，让审核策略按场景区分（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-biztype)）。需按场景区分策略时才创建；云端已有场景直接沿用名称，不重复声明。命名、来源选择与字段联动见[创建与导入审核业务场景](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)；已上线场景的变更判定与既有场景保护见[变更审核业务场景与既有场景保护](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)。

### ALIYUN::Aligreen::KeywordLib：文本库

`ALIYUN::Aligreen::KeywordLib` 创建文本库，维护关键词、相似文本、图片关键词或语音关键词名单（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-keywordlib)）。需要栈管理名单时创建；已有可用库直接沿用。排查见[文本库创建与排查](knowledge://clouds/aliyun/products/aligreen/keywordlib-configuration-troubleshooting.md)。

- 创建判定：`KeywordLibName` 与 `ResourceType` 必填；`LibType` 可选且无已核实默认值，须与场景匹配：`TEXT` 用 `textKeyword` 或 `similarText`，`IMAGE` 用 `textKeyword`，`VOICE` 用 `voiceText`，不能跨场景套用。
- 变更判定：`ResourceType` 与 `LibType` 不可更新，换场景或类型须新建并切换引用，切换完成前保留旧库；名称、场景绑定与启用可更新，`Enable` 默认 `true`。

### ALIYUN::Aligreen::AuditCallback：审计回调

`ALIYUN::Aligreen::AuditCallback` 创建审计回调，把机器审计或自助审计结果推送到 `Url` 指定的业务服务地址（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）；与 `ALIYUN::Aligreen::Callback` 是两类独立回调规则，不互相替代。需把审计结果主动推送给业务系统处置时才创建；只同步查询审计结果、不需推送的无需本资源。

- 创建即判定：`AuditCallbackName`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`、`Url` 五项必填。`CallbackTypes` 与 `CallbackSuggestions` 两组通知条件均必填、非空且取值独立；只接机器审计通知也不能省略人工审核结论列表，或把通知类型取值混入该列表。
- 改名判定：`AuditCallbackName` 不可更新，确需改名按新建目标回调并切换引用，不在旧回调上原地改名。
- 完整枚举、数量上限、名称口径、输入绑定与返回属性见[创建与配置审计回调](knowledge://clouds/aliyun/products/aligreen/auditcallback-setup.md)（常规新建只读此篇）；已上线回调的逐项变更与旧配置保护见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。

### ALIYUN::Aligreen::Callback：审核结果回调

`ALIYUN::Aligreen::Callback` 配置审核结果消息通知，把机器审核或自助审核结论推送到业务服务 URL（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）；只同步调用审核接口取结果的无需回调资源。创建命名、通知范围、数组约束、算法口径、参数与输出见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。通知不符预期、验签失败或要调整已上线回调时，按[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)分流处理。

## 资源依赖与通用边界

- 各资源属性直接位于 `Resources.<逻辑ID>.Properties`，无嵌套配置对象，不凭 API/SDK 参数名推断层级；四类资源可同栈并列声明或拆分到不同栈；`KeywordLib` 可经可选 `BizTypes` 以业务场景名称关联 `BizType`，除此之外互无属性级强制依赖，不虚构绑定字段。
- 离线核对只确认模板与文档口径；云端部署、权限、通知投递、接收联调与验签属部署后验证，须业务侧实测确认。
- 仅当字段或枚举未被入口与专题覆盖、摘录截断或口径冲突会改变本次结论、或已上线变更需确认 ROS 对不可更新属性的处置时，才读[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)，不遍历专题；常规新建与已覆盖的变更、排查不读该页。
