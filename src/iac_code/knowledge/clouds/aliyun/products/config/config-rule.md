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
- 仅托管规则可用的监控范围过滤（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6)对这几项均标注仅适用于基于托管规则创建的规则）：`ExcludeResourceIdsScope`（排除的资源 ID）、`RegionIdsScope`（地域）、`ResourceGroupIdsScope`（资源组）均为英文逗号分隔的 string；`TagKeyScope`/`TagValueScope` 按标签键/值过滤。`TagKeyLogicScope` 为标签键逻辑类型，官方未给出取值约束，使用前查 schema；该属性不允许更新。
- `RiskLevel`（integer）：不合规资源的风险等级，`1`=高危（critical）、`2`=警告（warning）、`3`=提示（info）。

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
