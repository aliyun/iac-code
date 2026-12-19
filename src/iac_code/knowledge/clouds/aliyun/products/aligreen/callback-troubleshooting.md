# 排查审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页面向已上线 `ALIYUN::Aligreen::Callback` 的配置调整与故障排查：更新路径判定、通知不符预期的条件排查、接收联调与验签失败、签名算法切换，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 属性表的“允许更新”列；创建时的命名、取值、数组约束与参数承载见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。

## 更新路径判定

已上线回调要调整配置、通知不符预期或验签失败时，先分流：变更先判定更新路径，通知不符预期先核对条件覆盖（见下文“通知不符预期的排查顺序”），验签失败先核算法口径。

- **可原地更新**（官方均标“是”）：`CallbackUrl` 换接收地址，新地址的接收服务须先就绪；`CallbackName` 改名，仍按配置专题命名规则取值；`CallbackTypes` 增减通知的审核方式；`CallbackSuggestions` 增减触发通知的审核结论。后两者改列表时仍受配置专题的枚举与长度约束。这四项在原资源上改属性即可，不必新建回调；只改目标属性取值或参数传入值，其余既有配置逐项原样保留。
- **不可更新**（官方标“否”）：仅 `CryptType`。签名算法在 `0` 与 `1` 之间切换不能靠原地改属性生效，按“切换签名算法”处理；一次变更同时含可更新属性与 `CryptType` 时，可更新部分拆开单独原地提交，算法切换走新建路径，不要整体按原地更新提交。
- 判定以属性最终取值为准：经参数承载时按部署实际传入值核对，`Ref` 换到另一参数但传入同一取值只算引用写法调整，不触发变更路径升级。不要与 `ALIYUN::Aligreen::BizType` 的更新面互套：BizType 仅 `Description` 可原地更新（见[场景变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)），两资源的允许更新判定各自独立。也不要把本节结论用于 `ALIYUN::Aligreen::AuditCallback`：其 `AuditCallbackName` 不可更新，改名须新建并切换，见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。

## 切换签名算法（如合规要求改用国密 SM3）

沿用“先建新、后切换、再收敛”的保护顺序（同[场景变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)），切换验证完成前旧回调与其验签实现保持可用：

1. 用新逻辑 ID 新建 `ALIYUN::Aligreen::Callback`，显式写入目标 `CryptType`，其余通知配置按业务需要并与旧回调逐项对照确定；旧回调资源、参数与输出引用原样保留，不先删旧。
2. 业务接收端按目标算法（取值口径见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)）实现或切换验签逻辑，与新回调联调；验证不通过则继续走旧回调，旧回调未被改动，回退无需额外恢复动作。
3. 切换接收方及模板中指向旧回调的输出引用；切换与联调属部署后验证，离线核对不能宣称已验证。
4. 确认全部通知走新回调后，才在请求明确要求的后续变更中移除旧回调声明。

ROS 栈更新对不可更新属性的实际处置（报错拒绝、触发替换还是要求重建）离线依据未给出结论，按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证 ROS 更新资源栈（UpdateStack）官方文档再下结论，核实前不宣称云端替换或删除结果，也不要把“直接改 `CryptType` 让栈更新自动替换”当作默认路径。

## 通知不符预期的排查顺序

审核来源或处置范围调整后通知不符预期，先区分条件未命中与接收/验签问题：

- 先核对 `CallbackTypes` 是否覆盖实际审核来源：按业务实际接入的审核方式对照 `machineScan`、`selfAudit`（含义与长度约束见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)）；经参数承载时按部署实际传入值核对。未覆盖该来源属通知范围条件未命中，先修正列表。
- 再核对 `CallbackSuggestions` 是否覆盖需处置的审核结论：新增需处置结论未写入列表时对应结果不会推送，先修正列表；收窄任一列表后对应结果不再推送属预期条件未命中，不是接收或验签故障。
- 两组条件均已覆盖仍收不到通知，才按接收问题继续：确认本次改动仅涉及四个可原地更新属性且栈更新已提交并执行成功（部署侧确认）；核对 `CallbackUrl` 最终取值与参数绑定，地址可达性与回调联调属部署后验证；联调显示请求已到达而业务侧拒绝时，再核对验签口径，两类问题不要混在一起归因。若同时改了 `CryptType`，按新建路径处理，不要假设算法已原地生效。
- 改了 `CryptType` 但验签行为不变或栈更新报错：该属性不可更新，回到新建切换路径，不要反复原地重试。
- 离线核对只能确认模板取值、绑定与约束，不能当作云端通知投递、联调或验签已通过的验证，也不要把离线核对结果写成云端联调结论。

## 验签失败排查

- 验签失败先核算法口径：读该回调实际生效的 `CryptType`（模板可经 `Fn::GetAtt` 输出 `CryptType` 暴露），按[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)的算法口径核对业务验签实现与密钥配置；按纯 SHA256 实现是最常见的口径错误，须改为对应的带密钥 HMAC-SHA256 或国密 SM3 实现。口径存疑时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)用 ROS `GetResourceType` 复核，不以 Terraform 文档口径覆盖 ROS 定义。
- [Terraform alicloud_aligreen_callback 文档](https://help.aliyun.com/zh/terraform/alicloud-aligreen-callback)把 `0` 写作 SHA256，与 ROS 正文不一致；ROS 编排、业务验签实现与排查统一按 ROS schema 口径，按纯 SHA256 实现验签会校验失败。
- 模板未写入 `CryptType` 时不要臆造默认算法：该属性可选，离线摘录未给出未显式配置时的服务默认口径；先按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查 `GetResourceType` 完整定义或官方文档确认，再核对业务验签实现，不默认按 `0`（HMAC-SHA256）排查。
- 签名字段位置、待签串拼接、密钥来源与编码细节离线摘录未给出，按官方文档与回调联调确认，不臆造实现细节。

## 易错边界

常见错误：通知不符预期时不先核对两组列表覆盖就按接收或验签故障排查、把条件未命中当作接收或验签故障、按纯 SHA256 实现验签、直接修改已上线回调的 `CryptType` 并指望原地生效、把离线核对写成云端联调或验签结论；逐项判定见上文对应小节。
