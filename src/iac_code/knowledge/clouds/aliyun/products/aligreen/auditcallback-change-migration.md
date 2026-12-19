# 变更审计回调与既有配置保护

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖已上线 `ALIYUN::Aligreen::AuditCallback` 的逐项变更判定、原地更新、新建切换与旧配置保护；新建时的必填项、完整枚举与数量上限、名称约束口径、输入绑定与输出见[创建与配置审计回调](knowledge://clouds/aliyun/products/aligreen/auditcallback-setup.md)。更新能力依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback) 的「允许更新」列，不要套用 `ALIYUN::Aligreen::Callback` 或 `ALIYUN::Aligreen::BizType` 的更新面。

## 逐项判定

- 更新能力：仅 `AuditCallbackName` 不可更新，`CryptType`、`CallbackTypes`、`CallbackSuggestions`、`Url` 均可原地更新。长度/字符集限制未核实不等于改名可原地更新——撤销无依据的名称限制不改变这条已核实的更新能力约束，业务确需改名（无论新名称形态）仍走新建切换。
- 先列出本次要改动的全部属性并逐项对照五项清单；任一属性不可更新，整次变更按新建切换处理，不提交为原地更新。
- 混合请求先拆分：改名部分走新建切换；可原地更新部分可随新回调一次写齐，也可在旧资源上单独提交，不顺带改写未请求配置。
- 判定以属性最终取值为准；`Ref` 换绑到另一输入但传入同一取值，只是引用写法调整，不触发迁移路径。

## 原地更新执行

- 只改目标取值，其余既有配置逐项保留；换 `Url` 前接收服务先就绪，`CryptType` 切换后业务验签实现同步匹配。
- 调整 `CallbackTypes` 或 `CallbackSuggestions` 时，只改请求变化的通知范围，取值与数量仍受[创建与配置审计回调](knowledge://clouds/aliyun/products/aligreen/auditcallback-setup.md)的枚举与上限约束；收窄任一列表后对应结果不再推送属预期，不是接收或验签故障。
- 地址可达、通知联调与验签属部署后验证，离线核对不覆盖这些结果。

## 新建切换与旧配置保护

按“先建新、后切换、再收敛”处理：

1. 用新逻辑 ID 新建目标 `ALIYUN::Aligreen::AuditCallback`，五项必填按[创建与配置审计回调](knowledge://clouds/aliyun/products/aligreen/auditcallback-setup.md)一次写齐；未请求变化项按旧回调实际取值复制，不臆造默认值，也不拆成“先新建、再原地改地址”。
2. 切换调用方与模板中旧回调的引用和输出；切换与部署后验证完成前，不删除、不改名旧回调，也不改未请求配置。验证不通过继续走旧回调，回退无需额外恢复；确认全部通知走新回调后，才在请求明确要求的后续变更中移除旧回调声明。
3. 不宣称栈自动替换或删除旧回调；栈更新对不可更新属性的处置未核实前，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询官方口径。
