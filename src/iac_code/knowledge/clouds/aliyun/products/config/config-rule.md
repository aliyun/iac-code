# 配置合规审计规则（ALIYUN::Config::Rule）

返回[配置审计（Config）产品入口](knowledge://clouds/aliyun/products/config/config.md)。

`ALIYUN::Config::Rule` 声明一条合规规则：按触发方式对 `ResourceTypesScope` 圈定的资源类型做合规评估，并标记不合规资源的风险等级。属性与输出的完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6)。

## 选择规则来源

- 托管规则：`SourceOwner: ALIYUN`，`SourceIdentifier` 填托管规则名，评估逻辑由阿里云维护，可用下文的监控范围过滤字段缩小审计面。
- 自定义规则：`SourceOwner: CUSTOM_FC`，`SourceIdentifier` 填自有函数的 ARN，评估逻辑由用户函数实现；下文的监控范围过滤字段不适用于自定义规则，写进去不会缩小评估范围，属设计错误而非格式问题。
- `SourceOwner` 与 `SourceIdentifier` 均不允许更新，切换规则来源或标识需重建资源。

## 触发方式与评估频率

- `ConfigRuleTriggerTypes`：`ConfigurationItemChangeNotification` 在资源配置变更时触发评估；`ScheduledNotification` 按计划定时触发。
- 定时场景用 `MaximumExecutionFrequency` 设置评估频率：`One_Hour`、`Three_Hours`、`Six_Hours`、`Twelve_Hours`、`TwentyFour_Hours`。官方标注可选；与触发类型的配套必填条件官方资料未完整给出，启用前查 GetResourceType 确认。
- `InputParameters`（map）向规则传输入参数，键取决于 `SourceIdentifier` 对应的具体规则，先查该规则的官方文档，不要猜测键名。

## 评估范围与风险等级

- `ResourceTypesScope`（list，必填）：被评估的资源类型，列表项为资源类型标识（如 `ACS::ECS::Instance`）。托管规则与自定义规则都必须给出，它不是托管规则专用的过滤字段。
- 仅托管规则可用的监控范围过滤（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6)对这几项均标注仅适用于基于托管规则创建的规则）：`ExcludeResourceIdsScope`（排除的资源 ID）、`RegionIdsScope`（地域）、`ResourceGroupIdsScope`（资源组）均为半角逗号（,）分隔的 string；`TagKeyScope`/`TagValueScope` 按标签键/值过滤。`TagKeyLogicScope` 为标签键逻辑类型，官方未给出取值约束，使用前查 schema；该属性不允许更新。
- `RiskLevel`（integer）：不合规资源的风险等级，`1`=高危（critical）、`2`=警告（warning）、`3`=提示（info）。

## 扩大审计范围时保护既有资源

场景：把存量资源纳入合规评估，或扩展 `ResourceTypesScope` 的被评估资源类型，同时需要部分既有资源（如处于整改窗口）暂不被判不合规。此时先区分圈定粒度，再按规则来源选择缩小机制，而不是动规则本身（字段语义见上文「评估范围与风险等级」，[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6)）：

- 圈定粒度从粗到细：资源类型（`ResourceTypesScope`，必填，托管与自定义规则都适用）→ 标签（`TagKeyScope`/`TagValueScope`，仅托管规则，按标签键/值过滤）→ 单个资源 ID（`ExcludeResourceIdsScope`，仅托管规则）。只豁免具体资源时选最细的 ID 级，不上移到类型级。
- 托管规则（`SourceOwner: ALIYUN`）用 `ExcludeResourceIdsScope` 按资源 ID 精确排除：多个资源 ID 用半角逗号（,）分隔在一个 string 中；该属性官方标注允许更新，调整排除名单走普通栈更新即可原地生效，无需重建或改名规则。
- 不得为豁免个别资源而从 `ResourceTypesScope` 删除整个资源类型：类型级圈定一删，该类型全部资源都会脱离审计，影响面远超要豁免的目标资源；只有整类资源都不再需要评估时才收窄类型列表，扩大范围应新增类型。
- 自定义函数规则（`SourceOwner: CUSTOM_FC`）不支持 `ExcludeResourceIdsScope` 等托管规则专用过滤字段，豁免只能由用户函数逻辑实现，不能用规则属性表达。
- `RuleName`、`SourceOwner`、`SourceIdentifier` 不允许更新；豁免个别资源不是重建理由，不应借重建或改名解决豁免问题。确需切换规则来源时才另行评估重建。

## 模板参数化边界

- schema 的“可选”只描述资源属性本身：若交付明确要求传入该属性（如 `Description`），它就是该次交付的必填输入，应建无默认参数并经 `Ref` 引用；只有需求明确给定固定文案时才写字面量。
- 枚举与 `AllowedValues` 是两层约束：`ConfigRuleTriggerTypes`、`RiskLevel`、`SourceOwner` 的官方取值是服务端语义范围；`AllowedValues` 是模板对用户输入的新增限制。官方 schema 标注枚举只说明服务端接受范围，不等于交付已指定取值限制；需求要求类型遵循资源定义时，也只决定参数 `Type`，不连带生成 `AllowedValues`。未明确要求取值限制时不要自动复制 schema 枚举，schema 未标注取值集合的属性更不要凭字段语义或常见取值编造。若需求明确要求按官方 schema 约束参数，则完整同步对应官方取值，例如 `SourceOwner` 为 `ALIYUN`/`CUSTOM_FC`，不要因只讨论托管规则而漏掉 `CUSTOM_FC`；需求另行指定更窄集合时按需求执行。完整枚举见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6)。
- 交付限定只用明确要求的字段、不另加元数据时，参数定义同样保持最小面：除 `Type` 与交付点名的约束或元数据（如 `AllowedValues`、`NoEcho`）外，不要自行补参数 `Description`、`Label`、`AssociationProperty` 等看似无害的说明或控制台体验字段；[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)的控制台体验类默认让位于交付的显式字段限制。

## 资源依赖

- Rule 可独立声明，不依赖 `ALIYUN::Config::Aggregator`；二者的关系与同栈组合方式见[管理多账号聚合审计的账号组](knowledge://clouds/aliyun/products/config/config-aggregator.md)。
- 自定义规则依赖用户自有的函数：函数须先可用，规则通过 `SourceIdentifier` 的 ARN 指向它。

## 输出与易错边界

- 常用输出：`ConfigRuleId`（规则 ID）、`ConfigRuleArn`（规则 ARN）。规则 ID 的输出属性是 `ConfigRuleId`，不是 `RuleId`；其余可用输出以官方文档的 `Fn::GetAtt` 返回值清单为准，不要使用清单之外的属性名。最短局部片段（占位符）：

```json
{"Fn::GetAtt": ["<规则逻辑ID>", "ConfigRuleId"]}
```

- `ConfigRuleTriggerTypes` 是 string，不要因名称是复数就写成列表。
- `EventSource` 只出现在输出属性中，不是输入 Property；`TagKeyLogicScope` 是输入属性但不在输出清单里。
