# 配置审计（Config）ROS 资源参考

本页覆盖阿里云配置审计（Config）原生 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）中的两个资源类型：`ALIYUN::Config::Rule`（合规审计规则）与 `ALIYUN::Config::Aggregator`（账号组），用于模板生成与离线校验。字段依据离线官方 GetResourceType 属性摘要及官方资源文档核对（来源见文末）；摘要截断或未覆盖之处已在文中逐项标注，任务需要时必须先查询官方 schema 确认。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

本页地址：`knowledge://clouds/aliyun/products/config/config.md`

## 导航与查询顺序

- 产品选型导航：[产品导航](knowledge://clouds/aliyun/products/index.md)；ROS 模板通用最佳实践：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)；参数规范（AssociationProperty、Label、NoEcho、分组等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 字段查询顺序：本页摘要 → ROS schema（`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`）→ 文末官方资源文档 URL。
- 临时错误处理：GetResourceType 返回 “temporarily unavailable” 或文档搜索出现名称解析失败（`Temporary failure in name resolution`）等临时错误时，短暂等待后原样重试同一调用一次；仍失败则不要反复重试，报告临时故障并回退到离线官方摘要，把未核实字段标记为待查官方 schema。不得据此判定 API 或产品不支持，也不得凭空补值。
- 本页未覆盖或标注截断的字段（如 `SourceOwner` 完整枚举、`SourceIdentifier` 自定义规则 ARN 细节、`ConfigRuleTriggerTypes` 定时触发取值、`AggregatorAccounts` 列表项结构、`InputParameters` 键结构、`TagKeyLogicScope` 语义、`MaximumExecutionFrequency` 与触发类型的配套条件），任务需要时必须先查官方 schema；无法确认则在交付说明中明示，不写入模板。

## 资源关系与典型场景

- `ALIYUN::Config::Rule`：合规审计规则，按触发方式对指定资源类型范围做合规评估，并标记不合规资源的风险等级。
- `ALIYUN::Config::Aggregator`：账号组（聚合器），定义多账号聚合审计的成员账号范围；聚合是 Config 服务侧能力。
- 在已核实的官方属性摘要中，两资源的 schema 互不包含引用对方 ID 的属性：二者相互独立，可在同一模板中分别声明，不存在内在的创建顺序依赖，聚合审计不通过 ROS 属性引用表达。不得凭字段名、产品概念或 API/SDK 参数推断二者存在 ROS 属性级引用或隐含依赖；任务若要求显式关联或先后顺序，先查询目标官方 schema 确认，再考虑 `DependsOn` 等通用机制。
- 典型组合场景：用 Rule 创建合规审计规则，用 Aggregator 创建账号组聚合审计结果；栈输出分别取 `ConfigRuleId`（规则 ID）与 `AggregatorId`（账号组 ID），示例见下文。该组合不构成产品全局限制，按任务实际要求的资源与输出裁剪，未要求的资源不添加。

## ALIYUN::Config::Rule（合规审计规则）

用途：声明一条配置审计合规规则，对指定资源类型范围做合规评估。以下属性均直接位于该资源的 `Properties` 下。

### 必填属性（6 项）

| 属性 | 类型（离线摘要） | 说明与约束 |
| --- | --- | --- |
| `RuleName` | string | 规则名称 |
| `ConfigRuleTriggerTypes` | string | 规则触发类型。已核实枚举 `ConfigurationItemChangeNotification`（资源配置变更时触发）；以 `Schedule` 开头的定时触发枚举在摘要中被截断，完整取值与语义使用前须查官方 schema |
| `SourceOwner` | string | 规则归属方。已核实枚举 `CUSTOM_FC`（自定义规则，用户所有）；托管规则对应取值在摘要中被截断，使用前须核对官方 schema |
| `SourceIdentifier` | string | 规则标识：托管规则填托管规则名称；自定义规则填对应 ARN（ARN 细节在摘要中截断，以官方 schema/文档为准） |
| `ResourceTypesScope` | list | 受规则评估的资源类型列表；如需参数化，可由 Json 类型参数经 `Ref` 传入列表值；列表项结构以官方 schema 为准 |
| `RiskLevel` | integer | 不合规资源的风险等级：`1`=critical（高危）、`2`=warning（警告）、`3`=info（提示） |

类型差异提示：离线摘要将 `ConfigRuleTriggerTypes` 标注为 string。任务明确指定参数类型与引用方式时按任务逐项落实；任务未指定时，先通过 ROS `GetResourceType` 或官方文档确认该字段类型与取值形态，再生成模板。不得凭猜测写值，也不得把某次任务的参数写法推广为产品全局约束。

### 可选属性与条件约束

仅在用户要求或条件必填时写入，不主动补齐可选默认值。以下属性均直接位于 `Properties` 下。

| 属性 | 类型 | 说明与启用条件 |
| --- | --- | --- |
| `Description` | string | 规则描述 |
| `InputParameters` | map | 规则输入参数设置，完整路径 `Properties.InputParameters`；具体键取决于 `SourceIdentifier` 对应的规则，离线摘要未覆盖，需要时查询该规则的官方文档 |
| `MaximumExecutionFrequency` | string | 合规评估频率，枚举：`One_Hour`、`Three_Hours`、`Six_Hours`、`Twelve_Hours`、`TwentyFour_Hours`；与触发类型的配套必填条件摘要未完整给出，定时触发场景先查官方 schema |
| `ExcludeResourceIdsScope` | string | 排除监控的资源 ID，多个用英文逗号分隔；仅适用于基于托管规则创建的规则 |
| `RegionIdsScope` | string | 监控的地域 ID，逗号分隔；仅适用于基于托管规则创建的规则 |
| `ResourceGroupIdsScope` | string | 监控的资源组 ID，逗号分隔；仅适用于基于托管规则创建的规则 |
| `TagKeyScope` | string | 监控的标签键；仅适用于基于托管规则创建的规则 |
| `TagValueScope` | string | 监控的标签值；仅适用于基于托管规则创建的规则 |
| `TagKeyLogicScope` | string | 离线摘要未提供描述，语义与取值须查官方 schema，不得凭字段名推断 |

条件约束：`SourceOwner` 为 `CUSTOM_FC` 时是自定义规则，上述各 `*Scope` 范围字段不适用（`TagKeyLogicScope` 语义未确认，以官方 schema 为准）；托管来源的具体枚举值因摘要截断未确认，判定时以官方文档为准。

### 输出属性（Fn::GetAtt 合法目标）

可用输出（离线摘要完整清单）：`ConfigRuleArn`、`ConfigRuleId`、`ConfigRuleTriggerTypes`、`Description`、`EventSource`、`ExcludeResourceIdsScope`、`InputParameters`、`MaximumExecutionFrequency`、`RegionIdsScope`、`ResourceGroupIdsScope`、`ResourceTypesScope`、`RiskLevel`、`RuleName`、`SourceIdentifier`、`SourceOwner`、`TagKeyScope`、`TagValueScope`。

- 常用：`ConfigRuleId`（规则 ID）、`ConfigRuleArn`（规则 ARN）。`Fn::GetAtt` 只能取上述列表内的属性，不要使用列表之外的属性名。
- 易错点：规则 ID 的输出属性是 `ConfigRuleId`，不是 `RuleId`；`EventSource` 只出现在输出属性中，不是输入 Property；`TagKeyLogicScope` 是输入属性但不在输出属性列表中。

## ALIYUN::Config::Aggregator（账号组）

用途：声明配置审计账号组，将成员账号的审计数据聚合到统一账号组。以下属性均直接位于该资源的 `Properties` 下。

### 必填属性

| 属性 | 类型 | 说明 |
| --- | --- | --- |
| `AggregatorName` | string | 账号组名称 |
| `Description` | string | 账号组描述。注意：`Description` 在本资源必填，而在 `ALIYUN::Config::Rule` 可选，易混淆 |

### 可选属性与条件约束

| 属性 | 类型 | 说明与启用条件 |
| --- | --- | --- |
| `AggregatorType` | string | 账号组类型，AllowedValues：`RD`（全局账号组）、`CUSTOM`（自定义账号组，默认值）、`FOLDER`（文件夹账号组）；取 `FOLDER` 时必须设置 `FolderId` |
| `FolderId` | string | 关联的文件夹 ID，可指定多个，用英文逗号分隔；当 `AggregatorType` 为 `FOLDER` 时条件必填（摘要该条件句截断，完整条件以官方 schema 为准） |
| `AggregatorAccounts` | list | 账号组中的成员账号，完整路径 `Properties.AggregatorAccounts`；当 `AggregatorType` 为 `RD` 时可为空，表示资源目录内全部账号；`CUSTOM` 场景用于指定成员账号。列表项嵌套字段结构离线摘要未覆盖，不得凭 Config API/SDK 参数推断 ROS 层级，需要时查询官方 schema |

### 输出属性（Fn::GetAtt 合法目标）

仅 `AggregatorId`（账号组 ID），不得使用其他属性名。最短局部示例（占位符）：

```json
{"Fn::GetAtt": ["<Aggregator资源逻辑ID>", "AggregatorId"]}
```

## 通用模板规则

- 用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本条为通用约束，适用于任何场景；禁止固化示例 ID 不代表可以忽略当前用户的命名要求。
- `Ref` 的合法目标：已声明的资源、已声明的参数或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法输出属性（属性须在该资源的可用输出列表内）；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组规则使用。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如未要求时不写 `AggregatorType: CUSTOM`）；用户明确指定的取值即使等于服务默认值也必须显式写入。常用可选能力见各资源节，按启用条件使用，由用户决定是否写入。
- 任务明确指定的参数类型（如 String、Number、Json）、`NoEcho` 等参数属性、`AllowedValues` 的取值与顺序、引用表达式与输出，逐项落实到模板，即使与本页示例写法不同，也按任务约束输出；`AllowedValues` 不得增删或重排。
- 条件资源：资源带 `Condition` 时，`Fn::GetAtt` 该资源的输出应带相同 `Condition`，避免条件为假时引用未创建的资源；`Fn::Equals`（将参数 `Ref` 与字面量比较）是常用的条件生成写法。
- 每个资源显式写出 `Properties`；仅使用用户指定的资源类型与输出。
- 修改既有模板时只调整目标资源，不得因本页只覆盖 Config 资源而删除模板中其他既有资源。
- 不得凭字段名或 API/SDK 参数推断 ROS 属性层级；嵌套字段以官方 schema 为准。
- 任务必需但本页未确认的字段，先查目标官方 schema；无法确认则明确说明，不引入未经核实的参数值、产品范围或部署能力。

## 典型场景最短局部示例

占位符示例（非完整模板、非命名建议；逻辑 ID、参数名、输出名与各占位值必须替换为用户/任务指定的内容）：

```json
{
  "Resources": {
    "<规则逻辑ID>": {
      "Type": "ALIYUN::Config::Rule",
      "Properties": {
        "RuleName": "<规则名称>",
        "ConfigRuleTriggerTypes": "ConfigurationItemChangeNotification",
        "SourceOwner": "<已核实的归属取值>",
        "SourceIdentifier": "<托管规则名或自定义规则ARN>",
        "ResourceTypesScope": ["<被评估资源类型>"],
        "RiskLevel": 2
      }
    },
    "<账号组逻辑ID>": {
      "Type": "ALIYUN::Config::Aggregator",
      "Properties": {
        "AggregatorName": "<账号组名称>",
        "Description": "<账号组描述>"
      }
    }
  },
  "Outputs": {
    "<规则ID输出名>": {"Value": {"Fn::GetAtt": ["<规则逻辑ID>", "ConfigRuleId"]}},
    "<账号组ID输出名>": {"Value": {"Fn::GetAtt": ["<账号组逻辑ID>", "AggregatorId"]}}
  }
}
```

## 交付前校验清单

1. JSON/YAML 语法有效；`ROSTemplateFormatVersion` 为 `2015-09-01`；每个资源显式给出 `Properties`。
2. 必填属性齐全：Rule 六项；Aggregator 的 `AggregatorName`、`Description`。
3. 类型与枚举：`RiskLevel` 为 integer 且取 1/2/3；`ResourceTypesScope` 为 list；`ExcludeResourceIdsScope`、`RegionIdsScope`、`ResourceGroupIdsScope` 为逗号分隔 string，`TagKeyScope`/`TagValueScope` 为标签键/值 string（摘要未标注多值分隔，多值形态须查官方 schema）；`MaximumExecutionFrequency`、`AggregatorType` 在各自枚举内。
4. 条件必填已落实：`AggregatorType=FOLDER` 时 `FolderId` 存在；各 `*Scope` 仅用于托管规则场景（`TagKeyLogicScope` 语义未确认，须查官方 schema）。
5. 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留；`Ref` 目标为已声明资源、参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性名在其可用输出清单内（Rule 用 `ConfigRuleId` 等；Aggregator 仅 `AggregatorId`）。
6. 未主动补齐可选默认值；未确认字段已查官方 schema 或已注明。
7. 条件资源与其输出的 `Condition` 一致。

本清单仅覆盖模板结构与离线校验，不验证库存、权限、部署或运行时健康。

## 官方来源

- `ALIYUN::Config::Rule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-rule#concept-5b574c6
- `ALIYUN::Config::Aggregator`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-config-aggregator

以上 URL 记录离线官方摘要的来源；字段类型、必填性、枚举与输出属性以官方文档完整内容及查询时的 ROS GetResourceType schema 为准，摘要截断处已在正文标注。