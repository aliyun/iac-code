# 创建与调整合规审计规则（ALIYUN::Config::Rule）

返回产品入口：[配置审计（Config）](knowledge://clouds/aliyun/products/config/config.md)。资源定义：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6>。

## 何时采用

需要对某类阿里云资源持续做合规评估、并把不合规资源按风险等级暴露出来时，声明 `ALIYUN::Config::Rule`；一个资源声明对应一条规则。规则作用在调用方账号的配置审计数据上，跨账号聚合视图由账号组承担；与账号组的资源关系见主入口。以下属性均直接位于该资源的 `Properties` 下。

必填六项：`RuleName`（string，规则名称）、`ConfigRuleTriggerTypes`（string，触发类型）、`SourceOwner`（string，规则归属方）、`SourceIdentifier`（string，规则标识）、`ResourceTypesScope`（list，被评估的资源类型列表）、`RiskLevel`（integer，不合规资源的风险等级）。`Description`（string，规则描述）可选。

## 先定规则来源：托管还是自定义

`SourceOwner` 与 `SourceIdentifier` 必须成对配置，来源直接决定标识填法和可用的范围字段。官方属性表给出 `SourceOwner` 的两个取值（完整定义见页首官方资源文档）：

- **托管规则（`SourceOwner` 取 `ALIYUN`）**：由阿里云维护，`SourceIdentifier` 填规则标识，即托管规则名称。
- **自定义规则（`SourceOwner` 取 `CUSTOM_FC`）**：规则由用户所有，`SourceIdentifier` 填自定义函数的 ARN；ARN 的具体形态摘录未给出，以官方定义为准。自定义规则依赖用户侧已有的函数实现，ROS 只声明规则，不代建实现。
- 不要把托管规则名称与 `CUSTOM_FC` 混用，也不要在两种来源之间只改其中一个属性；`SourceOwner` 与 `SourceIdentifier` 均不允许更新，来源切换的处置见下方“调整已有规则的生效条件”。

## 触发方式与评估频率

- `ConfigRuleTriggerTypes` 必填，string。官方属性表给出两种取值：`ConfigurationItemChangeNotification`（资源配置更改时触发）、`ScheduledNotification`（按计划触发）。不要因字段名为复数而擅自写成列表，也不要按时长字段推断取值。
- `MaximumExecutionFrequency`（string，可选）控制合规评估频率，官方属性表给出 `One_Hour`、`Three_Hours`、`Six_Hours`、`Twelve_Hours`、`TwentyFour_Hours`（完整定义见官方资源文档）。它与定时触发 `ScheduledNotification` 的配套必填条件官方摘录仍未给出，定时场景先查官方 schema 再决定是否必须写入，不凭经验写成既定产品事实。

## 评估范围与风险等级

- `ResourceTypesScope` 是被评估的资源类型列表，列表项形态以官方 schema 为准；交给调用方参数时的类型对应见「参数化时的类型对应」。
- `RiskLevel` 表示不合规资源的风险等级：`1`=高风险（critical）、`2`=中风险（warning）、`3`=低风险（info），schema 类型为 integer，必须写成整数。按业务对不合规的容忍度选档，它决定后续告警与治理的分级。直接写字面量时用整数而非带引号的字符串，参数化写法见「参数化时的类型对应」。

以下范围过滤字段都是 string，用于缩小规则的监控面，官方约束标注**仅 `SourceOwner` 为 `ALIYUN`（托管规则）时有效**；给 `CUSTOM_FC` 自定义规则添加这些字段不会缩小评估面，需要裁剪范围时先与调用方确认来源选择或另议方案：

- `ExcludeResourceIdsScope`：排除监控的资源 ID，多个用英文逗号分隔。
- `RegionIdsScope` / `ResourceGroupIdsScope`：监控的地域 ID、资源组 ID，多个用英文逗号分隔。
- `TagKeyScope` / `TagValueScope`：监控的标签键、标签值；摘录未标注多值分隔方式，需要多值时查官方定义。

`TagKeyLogicScope`（string，可选）是规则的标签键逻辑类型，官方约束列为“无”，**没有**仅托管适用的限定，不要随上述范围字段连带断言；取值与语义摘录未给出，不得凭字段名推断，写值前先查官方 schema。它不允许更新，见“调整已有规则的生效条件”。

## 输入参数

`InputParameters`（map，可选，完整路径 `Properties.InputParameters`）：规则输入参数。官方属性表仅给出取值示例 `{"cpuCount": "2"}`（示例，不构成通用键集合）；具体键与取值形态取决于 `SourceIdentifier` 指向的规则，查该条规则的官方文档，不要套用其他规则的键名。

## 参数化时的类型对应

属性交给调用方参数时，按官方属性表的类型列选参数语义，经 `Ref` 传入对应属性；调用方明确指定的参数类型、参数名与引用写法优先照写。字段类型与取值形态以官方 schema 为准，不要把某次任务的参数类型或引用写法推广为产品全局约束。

- string 属性（`RuleName`、`SourceOwner`、`SourceIdentifier`、`ConfigRuleTriggerTypes`、`Description`、`MaximumExecutionFrequency`、`TagKeyLogicScope` 与各范围过滤字段）用 `String` 参数；`ConfigRuleTriggerTypes` 名字带复数仍是 string，不要改用列表或 `Json` 参数承载。
- `ResourceTypesScope`（list）常见做法是用 `Json` 参数承载列表值，`RiskLevel`（integer）用 `Number` 参数承载等级；两者都不要用 `String` 参数代替，列表项与取值形态仍以官方 schema 为准。
- `InputParameters`（map）不是字符串，需要参数化时选能承载对象的参数类型，键与取值形态见上节。

参数元数据按调用方给出的字段和值逐项写，未要求就不补：`NoEcho`、`AllowedValues` 及其取值顺序按调用方要求保留，`RiskLevel`、`SourceOwner` 等必填属性不臆造默认等级或默认来源。通用元数据写法见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 调整已有规则的生效条件

官方属性表的“允许更新”列（<https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule>）把属性分成两类，直接决定是原地改值还是走新建/替换决策：

- **不允许更新**：`RuleName`、`SourceIdentifier`、`SourceOwner`、`TagKeyLogicScope`，普通栈更新不能改这些字段。
- **允许原地更新**：其余属性均标注允许更新，包括 `Description`、`ConfigRuleTriggerTypes`、`ResourceTypesScope`、`RiskLevel`、`InputParameters`、`MaximumExecutionFrequency` 及仅托管有效的范围过滤字段。调整评估范围、风险等级或输入参数可走普通更新，但仍要先核对上文的来源适用性与触发配套条件。

两类常见诉求的正确处置：

- **重命名规则，或把托管规则原地改为自定义函数规则**：前者要改 `RuleName`，后者要同时改 `SourceOwner` 与 `SourceIdentifier`（反向切换同理），都在不允许更新之列，不能按普通栈更新直接改。应先与调用方确认新建或替换策略（新规则如何命名、旧规则去留、引用如何迁移）再落模板；官方摘录未说明提交此类更新时 ROS/云端的具体行为，不得臆断是报错还是自动替换。
- **给自定义规则加地域过滤等范围条件**：`RegionIdsScope` 等范围字段虽允许更新，但仅 `SourceOwner` 为 `ALIYUN` 时有效（见上节），给 `CUSTOM_FC` 规则补写不会缩小评估面。先向调用方说明该限制，不要为满足字面需求写入无效字段。若调用方同意改用托管规则，这要同时改 `SourceOwner` 与 `SourceIdentifier`，二者都不允许更新，因此对已有规则只能按上一条的新建/替换策略处理，不能当成一次原地更新；若必须保留 `CUSTOM_FC`，范围裁剪无法靠这些字段实现，需与调用方另议方案，不臆断服务侧行为。`TagKeyLogicScope` 无托管限定，但同样不允许更新，不要与范围字段连带处理。

调整规则不改变输出契约：仍只引用已核实的输出属性，规则 ID 用 `ConfigRuleId`（见下节），不新增未核实的输出名；规则按条件创建时，对应栈输出使用同一 `Condition`（见主入口）。

## 输出与易错边界

可用输出属性（离线摘录清单，完整定义以官方资源文档为准）：`ConfigRuleArn`、`ConfigRuleId`、`ConfigRuleTriggerTypes`、`Description`、`EventSource`、`ExcludeResourceIdsScope`、`InputParameters`、`MaximumExecutionFrequency`、`RegionIdsScope`、`ResourceGroupIdsScope`、`ResourceTypesScope`、`RiskLevel`、`RuleName`、`SourceIdentifier`、`SourceOwner`、`TagKeyScope`、`TagValueScope`。

- 常用 `ConfigRuleId`（规则 ID）和 `ConfigRuleArn`（规则 ARN）。最短局部片段（占位符，逻辑 ID 按实际模板替换）：

```json
{"Fn::GetAtt": ["<规则逻辑ID>", "ConfigRuleId"]}
```

- `EventSource` 只出现在输出属性中，不是可写入的输入 Property；`TagKeyLogicScope` 是输入属性但不在输出清单内，不能作为 `Fn::GetAtt` 目标。

## 字段查证四步流程

本页与主入口只记录已核对的判断，不是完整属性表；文中取值以官方资源文档的完整定义为准，示例性取值不构成完整枚举或校验白名单。

1. **定来源**：先判断托管还是自定义规则，成对核对 `SourceOwner` 与 `SourceIdentifier`——托管规则用规则名，自定义规则用 ARN，不要在两种来源之间只改其中一个属性。
2. **定触发与范围**：核对 `ConfigRuleTriggerTypes`、必要时 `MaximumExecutionFrequency`，再核对 `ResourceTypesScope`、`InputParameters` 的键与各范围字段是否适用于当前规则来源；修改已有规则时先按“调整已有规则的生效条件”区分原地更新与新建/替换决策。
3. **查官方 schema（只查未核实项）**：已在本页核实的属性名、类型与取值可直接使用，不需要为再确认一遍而调用接口（查证顺序见主入口）。必须查官方定义的位置包括自定义规则函数 ARN 细节、`ScheduledNotification` 与 `MaximumExecutionFrequency` 的配套必填条件、`InputParameters` 的键、`TagKeyScope`/`TagValueScope` 多值形态、`TagKeyLogicScope` 的取值与语义，以及变更不允许更新属性时 ROS 的实际行为。使用 `GetResourceType`（如 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "ALIYUN::Config::Rule"})`），或直接查本页顶部官方资源文档。查不到就标注未核实，不写入模板。
   参数元数据方面：Config 规则属性没有已核实的专用 `AssociationProperty` 取值，不要凭字段名自造；其余元数据纪律见「参数化时的类型对应」。
4. **处理临时故障**：`GetResourceType` 返回 “temporarily unavailable”，或文档检索出现名称解析失败（`Temporary failure in name resolution`）等临时错误时，短暂等待后原样重试同一调用一次；仍失败就停止重试，报告临时故障并回退到离线官方摘录，把受影响字段标记为待查。不得据此判定 API 或产品不支持，也不得凭空补值。
