# 创建与调整合规审计规则（ALIYUN::Config::Rule）

返回产品入口：[配置审计（Config）](knowledge://clouds/aliyun/products/config/config.md)。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6>。

## 何时采用

需要对某类阿里云资源持续做合规评估、并把不合规资源按风险等级暴露出来时，声明 `ALIYUN::Config::Rule`；一个资源声明对应一条规则。规则作用在调用方账号的配置审计数据上，跨账号聚合视图由账号组承担；与账号组的资源关系见主入口。以下属性均直接位于该资源的 `Properties` 下。

必填六项：`RuleName`（string，规则名称）、`ConfigRuleTriggerTypes`（string，触发类型）、`SourceOwner`（string，规则归属方）、`SourceIdentifier`（string，规则标识）、`ResourceTypesScope`（list，被评估的资源类型列表）、`RiskLevel`（integer，不合规资源的风险等级）。`Description`（string，规则描述）可选。

## 先定规则来源：托管还是自定义

`SourceOwner` 与 `SourceIdentifier` 必须成对配置，来源直接决定标识填法和可用的范围字段：

- **托管规则**：由阿里云维护，`SourceIdentifier` 填托管规则名称，`SourceOwner` 取托管来源对应的取值。托管来源的取值在离线摘录中被截断，写值前用 `GetResourceType` 或官方资源文档确认，不要凭 `CUSTOM_FC` 反推另一个取值。
- **自定义规则**：`SourceOwner` 取已核实的 `CUSTOM_FC`（规则由用户所有），`SourceIdentifier` 填对应自定义规则的 ARN；ARN 的具体形态在摘录中被截断，以官方定义为准。自定义规则依赖用户侧已有的规则实现，ROS 只声明规则，不代建实现。
- `CUSTOM_FC` 只是已核实的部分取值，不是完整枚举。不要把托管规则名称与 `CUSTOM_FC` 混用，也不要在两种来源之间只改其中一个属性。

## 触发方式与评估频率

- `ConfigRuleTriggerTypes` 必填，离线摘录标注为 string。已核实取值 `ConfigurationItemChangeNotification`（资源配置变更时触发）是常见示例；定时触发取值在摘录中被截断（仅可见以 `S` 开头的片段），完整取值与语义先查官方 schema。不要因字段名为复数而擅自写成列表，也不要按时长字段推断取值。
- `MaximumExecutionFrequency`（string，可选）控制合规评估频率，摘录给出的取值为 `One_Hour`、`Three_Hours`、`Six_Hours`、`Twelve_Hours`、`TwentyFour_Hours`（完整定义见官方资源文档）。它与触发类型的配套必填条件在摘录中未完整给出，定时触发场景先查官方 schema 再决定是否必须写入。
- 字段类型与取值形态以官方 schema 为准；不要把某次任务的参数类型或引用写法推广为产品全局约束。

## 评估范围与风险等级

- `ResourceTypesScope` 是被评估的资源类型列表；需要参数化时，常见做法是用 Json 类型参数经 `Ref` 传入列表值，列表项形态以官方 schema 为准。
- `RiskLevel` 表示不合规资源的风险等级：`1`=高危（critical）、`2`=警告（warning）、`3`=提示（info），必须写成整数。按业务对不合规的容忍度选档，它决定后续告警与治理的分级。

以下范围过滤字段都是 string，用于缩小托管规则的监控面，**仅适用于基于托管规则创建的规则**；`SourceOwner` 为 `CUSTOM_FC` 时不适用：

- `ExcludeResourceIdsScope`：排除监控的资源 ID，多个用英文逗号分隔。
- `RegionIdsScope` / `ResourceGroupIdsScope`：监控的地域 ID、资源组 ID，多个用英文逗号分隔。
- `TagKeyScope` / `TagValueScope`：监控的标签键、标签值；摘录未标注多值分隔方式，需要多值时查官方定义。
- `TagKeyLogicScope`：离线摘录未给出描述，语义与取值未确认，不得凭字段名推断，先查官方 schema。

## 输入参数

`InputParameters`（map，可选，完整路径 `Properties.InputParameters`）：规则输入参数，具体键取决于 `SourceIdentifier` 指向的规则，离线摘录未覆盖。查该条规则的官方文档，不存在通用键集合，不要套用其他规则的键名。

## 输出与易错边界

可用输出属性（离线摘录清单，完整定义以官方资源文档为准）：`ConfigRuleArn`、`ConfigRuleId`、`ConfigRuleTriggerTypes`、`Description`、`EventSource`、`ExcludeResourceIdsScope`、`InputParameters`、`MaximumExecutionFrequency`、`RegionIdsScope`、`ResourceGroupIdsScope`、`ResourceTypesScope`、`RiskLevel`、`RuleName`、`SourceIdentifier`、`SourceOwner`、`TagKeyScope`、`TagValueScope`。

- 常用 `ConfigRuleId`（规则 ID）和 `ConfigRuleArn`（规则 ARN）。最短局部片段（占位符，逻辑 ID 按实际模板替换）：

```json
{"Fn::GetAtt": ["<规则逻辑ID>", "ConfigRuleId"]}
```

- `EventSource` 只出现在输出属性中，不是可写入的输入 Property；`TagKeyLogicScope` 是输入属性但不在输出清单内，不能作为 `Fn::GetAtt` 目标。

## 字段查证四步流程

本页与主入口只记录已核对的判断，不是完整属性表；文中给出的取值只是常见示例，不是完整枚举或校验白名单。

1. **定来源**：先判断托管还是自定义规则，成对核对 `SourceOwner` 与 `SourceIdentifier`——托管规则用规则名，自定义规则用 ARN，不要在两种来源之间只改其中一个属性。
2. **定触发与范围**：核对 `ConfigRuleTriggerTypes`、必要时 `MaximumExecutionFrequency`，再核对 `ResourceTypesScope`、`InputParameters` 的键与各 `*Scope`（含标签范围字段）是否适用于当前规则来源。
3. **查官方 schema**：写值前必须查官方定义的位置包括 `SourceOwner` 完整枚举、自定义规则 ARN 细节、定时触发取值、`MaximumExecutionFrequency` 与触发类型的配套条件、`InputParameters` 的键、`TagKeyScope`/`TagValueScope` 多值形态、`TagKeyLogicScope` 语义与取值。使用 `GetResourceType`（如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::Config::Rule"})`），或直接查本页顶部官方资源文档。查不到就标注未核实，不写入模板。
4. **处理临时故障**：`GetResourceType` 返回 “temporarily unavailable”，或文档检索出现名称解析失败（`Temporary failure in name resolution`）等临时错误时，短暂等待后原样重试同一调用一次；仍失败就停止重试，报告临时故障并回退到离线官方摘录，把受影响字段标记为待查。不得据此判定 API 或产品不支持，也不得凭空补值。
