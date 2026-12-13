# 查询并复用已有伸缩规则

字段与输出依据：[DATASOURCE::ESS::ScalingRule ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ess-scalingrule)。

## 何时采用

- 伸缩规则已存在，由控制台、API 或其他资源栈管理，模板只需要读取其 ARI、名称、所属伸缩组或规则配置时，使用 `DATASOURCE::ESS::ScalingRule`。
- 该资源是只读数据源，不能创建、修改或删除伸缩规则，也不能替代伸缩规则创建或更新资源。
- 查询目标必须已存在且可按 ID 访问；参数或字面量传入的 `ScalingRuleId` 本身不证明规则存在，有效性由调用方或栈外流程负责。

## 复用已有规则与同栈创建

- 规则在栈外管理且需要向模板输出配置时，使用数据源读取。`ScalingRuleId` 可来自调用方提供的 `String` 参数或已声明资源输出。
- 规则由本模板创建且资源类型可用时，优先直接引用创建资源的合法输出，避免为读取刚创建的对象增加查询和依赖；数据源更适合跨栈或栈外复用。
- 报警任务关联规则前，先确认目标属性需要的标识符类型。本数据源同时输出 `ScalingRuleId` 与 `ScalingRuleAri`：前者用于查询，后者是规则唯一标识，常用于 `ALIYUN::ESS::AlarmTask` 的 `AlarmAction`，相关决策见[配置事件触发报警任务](knowledge://clouds/aliyun/products/ess/alarm-task.md)。

## 输入与刷新

- `ScalingRuleId` 必填，类型为 String，指向要查询的伸缩规则。
- `RefreshOptions` 可选，用于资源栈更新时数据源的刷新策略，常见取值为 `Always` 与 `Never`。只在明确需要控制更新时的读取行为时填写，完整定义以官方 schema 为准。
- `RefreshOptions` 只影响数据源刷新，不是伸缩规则本身的更新或修复策略。

## 输出选择

常用 `Fn::GetAtt` 输出按业务用途分组：

- 规则标识与归属：`ScalingRuleId`、`ScalingRuleAri`、`ScalingRuleName`、`ScalingGroupId`、`ScalingRuleType`。
- 调整动作：`AdjustmentType`、`AdjustmentValue`、`MinAdjustmentMagnitude`、`StepAdjustments`、`Cooldown`。
- 目标追踪与预测：`TargetValue`、`MetricName`、`PredictiveScalingMode`、`PredictiveTaskBufferTime`、`PredictiveValueBehavior`、`PredictiveValueBuffer`。
- 容量与预热：`MinSize`、`MaxSize`、`InitialMaxSize`、`EstimatedInstanceWarmup`、`DisableScaleIn`。
- 自动报警任务：`Alarms`、`ScaleInEvaluationCount`、`ScaleOutEvaluationCount`。

本清单用于选型和引用判断，不作为校验白名单；完整输出定义以官方资源文档为准。

## 容易踩什么坑

- 把只读数据源误用为创建、修改或修复伸缩规则的方式。
- 查询输入用 `ScalingRuleId`，报警动作通常用 `ScalingRuleAri`，两者混用会导致关联目标错误。
- `ScalingGroupId` 输出可以核对规则归属，但不等于报警任务已绑定该伸缩组；绑定仍需创建 `ALIYUN::ESS::AlarmTask`。
- 未核实 `Alarms`、`StepAdjustments` 等复合输出的内部层级前，不要引用其子字段。
- 查询成功只说明当前详情可读，不表示规则配置符合业务目标或运行时健康。
