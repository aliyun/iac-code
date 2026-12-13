# 报警任务与伸缩规则数据源的接线与字段核对

回链：[弹性伸缩产品入口](knowledge://clouds/aliyun/products/ess/ess.md)。本页承接“为伸缩组配置报警任务并查询关联伸缩规则”场景的接线核对、字段与输出细节和最短局部示例；资源关系与依赖判断见主入口，指标类型与触发条件的选型决策见[报警任务选型与适用条件](knowledge://clouds/aliyun/products/ess/alarm-task-selection.md)。

## 接线核对项（仅限本场景，不构成产品全局限制）

1. 报警任务 `Properties.ScalingGroupId` 的引用来源与数据源输出 `ScalingGroupId` 应指向同一伸缩组。
2. `Properties.AlarmAction` 中的规则 ARI 应与被查询规则的 `ScalingRuleAri` 输出对应；`AlarmAction` 填 ARI（长度 1–5，`Length: {Min: 1, Max: 5}`），数据源输入填普通 `ScalingRuleId`。
3. 输出只能对已声明资源取其合法属性：报警任务取 `AlarmTaskId`，数据源取下节所列输出属性。

`AlarmAction` 中的规则是否必须与 `ScalingGroupId` 同属一个伸缩组，现有官方摘录未明确，需要时以完整官方文档核对。数据源与报警任务无创建依赖，“查询 → 接线”只是取值关系，不要指望数据源保证规则或伸缩组存在。

## 字段与参数细节

依据：[ALIYUN::ESS::AlarmTask 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask)、[DATASOURCE::ESS::ScalingRule 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ess-scalingrule)。必填与条件必填属性见主入口，取值枚举与组合决策见选型专题，此处不重复。

- 参数类型对应：string 属性（`MetricName`、`ScalingGroupId`、`ScalingRuleId` 等）对应 `String` 参数，`Threshold`（number）与 `GroupId`（integer）对应 `Number` 参数，`AlarmAction`（list）可写 JSON 数组字面量或由 `Json` 参数整体传入。参数元数据（`NoEcho`、`AssociationProperty` 等）的通用规范见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- `ALIYUN::ESS::AlarmTask` 可选字段：`Dimensions`（list，如填写至少 1 项，`Length: {Min: 1}`，每项必填字符串字段 `DimensionKey`、`DimensionValue`）；`Name`、`Description`（string，允许更新）。
- `DATASOURCE::ESS::ScalingRule` 的 `ScalingRuleId` 既是必填输入也是输出属性，输出取回所查询规则的 ID。

## 数据源可用输出属性

`Fn::GetAtt` 共 24 项：`AdjustmentType`、`AdjustmentValue`、`Alarms`、`Cooldown`、`DisableScaleIn`、`EstimatedInstanceWarmup`、`InitialMaxSize`、`MaxSize`、`MetricName`、`MinAdjustmentMagnitude`、`MinSize`、`PredictiveScalingMode`、`PredictiveTaskBufferTime`、`PredictiveValueBehavior`、`PredictiveValueBuffer`、`ScaleInEvaluationCount`、`ScaleOutEvaluationCount`、`ScalingGroupId`、`ScalingRuleAri`、`ScalingRuleId`、`ScalingRuleName`、`ScalingRuleType`、`StepAdjustments`、`TargetValue`。

`Alarms`、`StepAdjustments` 等复合输出的内部结构现有摘录未展开，需要时查官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 最短局部示例（占位符）

`<...>` 为占位符；示例仅示意结构与引用写法，不是完整模板。条件启用资源时，引用其属性的输出须声明相同 `Condition`（通用条件部署实践见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）：

```json
{
  "Resources": {
    "<报警任务逻辑ID>": {
      "Type": "ALIYUN::ESS::AlarmTask",
      "Properties": {
        "ScalingGroupId": {"Ref": "<伸缩组ID参数>"},
        "AlarmAction": {"Ref": "<报警动作Json参数>"},
        "MetricName": {"Ref": "<指标名参数>"},
        "Threshold": {"Ref": "<阈值参数>"}
      }
    },
    "<规则查询逻辑ID>": {
      "Type": "DATASOURCE::ESS::ScalingRule",
      "Properties": {"ScalingRuleId": {"Ref": "<伸缩规则ID参数>"}}
    }
  },
  "Outputs": {
    "<报警任务输出>": {"Value": {"Fn::GetAtt": ["<报警任务逻辑ID>", "AlarmTaskId"]}},
    "<规则ID输出>": {"Value": {"Fn::GetAtt": ["<规则查询逻辑ID>", "ScalingRuleId"]}}
  }
}
```
