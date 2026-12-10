# 配置事件触发报警任务

字段依据：[ALIYUN::ESS::AlarmTask ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask#concept-kb5-svz-qgb)。

## 何时采用

- 伸缩组已经存在或由同一模板创建，且希望在 CloudMonitor 指标达到阈值条件后执行一个或多个伸缩规则时，使用 `ALIYUN::ESS::AlarmTask` 创建事件触发（报警）任务。
- 需要按固定时间点或周期扩缩容、创建伸缩组、创建或修改伸缩规则时，报警任务不是对应能力；先核对对应 ESS 资源或定时任务能力，再选型。
- 只需读取既有伸缩规则详情时，不创建本资源，改用 `DATASOURCE::ESS::ScalingRule`，见[查询并复用已有伸缩规则](knowledge://clouds/aliyun/products/ess/scaling-rule-datasource.md)。

## 依赖什么

- **伸缩组**：`ScalingGroupId` 必填，指定报警任务所属伸缩组。伸缩组须已存在，或由同栈其他资源创建；栈外伸缩组以参数或字面量传入时，模板本身不校验其存在。
- **伸缩规则**：`AlarmAction` 必填，为要执行的伸缩规则标识列表，长度 1–5，规则须已存在且可执行。常见写法使用规则 `ScalingRuleAri`；标识完整要求以官方资源定义为准，不要与普通 `ScalingRuleId` 混用。
- **自定义指标**：`MetricType` 为 `custom` 时，`GroupId` 必填，表示自定义指标所属应用分组；使用 `system` 指标时不需要为补齐表单而添加无关分组。

## 关键配置判断

- `MetricName` 必填，合法取值随 `MetricType` 变化：`system` 使用 CloudMonitor 系统指标，`custom` 使用上报的自定义指标；完整指标清单以官方资源定义为准，不要臆造指标名。
- 触发口径由 `Threshold`、`ComparisonOperator`、`Period`、`Statistics`、`EvaluationCount` 共同决定。`ComparisonOperator` 常见取值为 `>=`、`<=`、`>`、`<`；`Statistics` 常见取值为 `Average`、`Minimum`、`Maximum`，并与所选指标的统计定义匹配。
- `Period` 为统计周期，单位为秒。官方资源页面常见列出 `60`、`120`、`300`、`900`，离线 `GetResourceType` 摘录还包含 `15`；采用前以当前官方 schema 为准，不把本说明当作完整枚举或校验白名单。
- `EvaluationCount` 表示触发前需达到阈值的次数，最小值为 1；`Dimensions` 为监控维度列表，至少 1 项，条目内部结构以官方资源定义为准，不凭字段名推断层级。
- 可选属性仅在业务要求或条件必填时填写，不主动补齐默认值；`Name`、`Description` 等仅在需要标识或说明任务时填写。

## 输出与条件启用

- 可用输出属性为 `AlarmTaskId`，供模板 Outputs 或其他资源引用。
- 若按 ROS 条件启用本资源，引用其输出的条目应遵循通用条件规则，避免条件不满足时输出引用不存在的资源；通用写法见[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩什么坑

- 只配置 `ScalingGroupId` 与 `Threshold` 不足以创建报警任务：`AlarmAction` 与 `MetricName` 同为必填。
- `AlarmAction` 为空、超过 5 项或误写成单个字符串，不符合列表长度约束。
- 自定义指标场景遗漏 `GroupId`，系统指标场景误加无关分组。
- `ScalingRuleId`、`ScalingRuleAri`、`ScalingGroupId` 三类标识混用，导致关联目标或核对对象错误。
- `MetricName`、`Period`、`Statistics` 与指标定义不匹配，导致触发判断与预期不一致。
- 模板字段和引用校验通过，不代表伸缩组、规则、指标或权限在云端可用。
