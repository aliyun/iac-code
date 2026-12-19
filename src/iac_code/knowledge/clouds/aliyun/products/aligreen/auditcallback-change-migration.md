# 变更审计回调与既有配置保护

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页面向已上线 `ALIYUN::Aligreen::AuditCallback` 的变更决策：名称不可更新而地址等属性可原地更新的判定、改名走新建切换的迁移顺序、旧回调与未请求配置的保护，以及与 `ALIYUN::Aligreen::Callback` 的规则区分，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback) 属性表的“必须”与“允许更新”列；完整字段表和可运行 YAML/JSON 示例见官方页面，本页不复制部署模板。审核结果回调的知识见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)与[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

## 更新路径判定

已上线审计回调要改名或换接收地址时，先逐个属性判定，再决定整条变更走哪条路径；不要按另一类回调的更新能力整体套用。

- 官方属性表口径：`AuditCallbackName` 必填、允许更新为“否”；`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions` 必填、允许更新为“是”。
- 仅换接收地址：名称不变时在原资源上原地更新 `Url`，只改目标取值，其余四项既有配置逐项原样保留；新地址的接收服务先就绪。地址可达性与回调联调属部署后验证，离线核对不能宣称已验证。
- 仅调整验签算法或通知范围：同样在原资源上原地更新对应属性。`CryptType` 在 `SHA256`（HMAC-SHA256）与 `SM3`（国密 SM3）之间切换可在原资源上更新，业务验签实现须同步匹配；这与 `Callback` 的 `CryptType` 不可更新是反向规则，不得互套。`CallbackTypes`、`CallbackSuggestions` 的取值与长度约束见下文新建要求。
- 改名（如命名规范调整）：名称不可更新，原地改属性达不到目标，须新建目标审计回调并切换引用。
- 同批请求同时改名并换地址：逐项判定后，名称变化已使该条变更走新建切换路径；新建目标回调时直接携带目标 `Url` 与其余必填配置，不拆成“先新建、再原地改地址”两步。不要因“地址可更新”把混合请求整体按原地更新提交，也不要因“名称不可更新”把名称不变、仅换地址的请求升级为新建。

## 新建切换与旧配置保护顺序

改名迁移沿用“先建新、后切换、再收敛”的保护顺序：

1. 用新逻辑 ID 新建目标 `ALIYUN::Aligreen::AuditCallback`，显式写入目标 `AuditCallbackName`（不超过 20 个字符，可用中文、英文、数字、下划线）。五项属性均必填，目标取值一次写齐：`Url` 为检测结果回调地址；`CryptType` 取 `SHA256` 或 `SM3`；`CallbackTypes` 从 `machineScan`（机器审计结果通知）、`selfAudit`（自助审计通知）中选择，最多 2 组；`CallbackSuggestions` 从 `block`（违规）、`review`（疑似违规）、`pass`（通过）中选择，最多 3 组。未请求变化的项按旧回调实际取值逐项对照复制，不臆造默认值。旧回调资源、参数与输出引用原样保留，不先删旧。
2. 切换调用方与模板中指向旧回调的引用和输出；输出用本类型的 `Fn::GetAtt` 返回属性（`AuditCallbackName`、`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`），不带 `Callback` 类型的输出名。切换与部署后验证完成前旧回调保持可用，验证不通过继续走旧回调，回退无需额外恢复动作。
3. 确认全部通知走新回调后，才在请求明确要求的后续变更中移除旧回调声明；未请求的既有配置不删不改。ROS 更新资源栈对不可更新属性的实际处置（报错拒绝、触发替换还是要求重建）官方摘录未给出结论，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证后再下结论；不宣称栈会自动替换或删除旧回调，也不把“直接改名称让栈更新自动替换”当作默认路径。

## 与审核结果回调的类型区分

`ALIYUN::Aligreen::AuditCallback` 与 `ALIYUN::Aligreen::Callback` 是两类独立回调规则，字段、更新能力与输出各自独立，常见互套点：

- 名称：审计回调 `AuditCallbackName` 必填且不可更新，改名走新建；审核结果回调 `CallbackName` 可原地更新。两条规则相反。
- 算法：审计回调 `CryptType` 必填、字符串 `SHA256`/`SM3`、可原地更新；审核结果回调 `CryptType` 可选、整数 `0`/`1`、不可更新（口径见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)）。
- 输出：审计回调返回 `AuditCallbackName`、`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`，无 `CallbackId`；审核结果回调返回 `CallbackId`、`CallbackName` 等。指定审计回调时，输出表达式不能借用 `CallbackName` 或 `CallbackId`。
- 输入绑定：部署方案指定资源类型后，每个属性绑定该类型专属参数，参数按所绑属性原名命名（方案未另行指定时），字符串用 `String`、列表用 `Json`；不误用另一资源的参数或属性名，也不把启用/投递开关等控制用途参数绑为属性取值，换绑输入不改输出表达式所属类型与返回属性。
- 必填表达：外部输入需要“无默认值且必填”时，用省略 `Default` 的参数承载，属性继续 `Ref` 该参数；未提供值且无 `Default` 时 ROS 会报错。`Required` 只影响前端是否显示必填，不影响参数校验，除部署方案明确要求该展示字段外，不为资源属性必填额外添加。依据[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)核对 `Default`、`Required` 与参数层校验口径。
- 输入约束边界：`CryptType` 的 `SHA256`/`SM3` 是资源属性取值口径；参数层 `AllowedValues` 仅在部署方案明确要求限制输入时写入。未要求时不自动把 schema 枚举复制为参数校验，也不因此改绑或新增输入；参数语法见[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- 两类回调与 `ALIYUN::Aligreen::BizType` 均无属性级依赖，`DependsOn` 仅在部署方案明确要求创建顺序时使用（通用边界见主入口）。

## 易错边界

常见错误：把审核结果回调“名称可原地改名”套到审计回调、把审计回调“算法可原地更新”反向套到审核结果回调、混合请求不逐项判定就整体按原地更新或整体新建、新建目标回调时遗漏必填项或臆造默认值、切换与部署后验证完成前删除旧回调或顺手清理未请求配置、宣称栈更新会自动替换或删除旧回调、指定审计回调却用审核结果回调的属性/参数/输出表达式。逐项判定见上文对应小节。
