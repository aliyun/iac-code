# 弹性伸缩（Auto Scaling，ESS）ROS 资源指引

弹性伸缩（ESS）按业务负载自动增减伸缩组内的实例数量：伸缩组定义实例范围与边界，伸缩规则定义扩缩动作，报警任务把云监控指标接到伸缩规则上，指标满足阈值条件即自动扩缩。本页面向 ROS 原生模板（`ROSTemplateFormatVersion: "2015-09-01"`）中 ESS 资源的选型与编写，覆盖事件触发报警任务 `ALIYUN::ESS::AlarmTask` 与伸缩规则数据源 `DATASOURCE::ESS::ScalingRule`；其余 ESS 资源类型（伸缩组、伸缩配置、伸缩规则的创建资源等）不在本页覆盖范围，使用前以 ROS `GetResourceType` 核对官方 schema。

相关 Wiki：
- [产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、`Ref`/`Fn::GetAtt` 等通用函数规则）
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（参数类型、`NoEcho`、`AssociationProperty` 等通用规范）

## 资源关系与依赖

典型场景：为伸缩组配置报警任务，并查询模板外已存在的伸缩规则。

- 伸缩组是伸缩规则与报警任务的载体。`ALIYUN::ESS::AlarmTask` 通过 `Properties.ScalingGroupId` 关联伸缩组，指标满足阈值条件后执行 `Properties.AlarmAction` 关联的伸缩规则，对应规则须已存在。
- `DATASOURCE::ESS::ScalingRule` 只读查询一条已存在的伸缩规则，不创建或修改云端资源，与报警任务无创建依赖。规则由本模板创建时，优先直接引用该资源的合法输出属性；规则在模板外已存在时，用数据源查询，输出经 `Fn::GetAtt` 供其他资源属性或 Outputs 引用。
- ID 以参数或字面量传入时，模板不保证目标资源存在，须由调用方或栈外资源保证；`Ref` 引用模板内已声明资源时，ROS 建立隐式依赖。
- `AlarmAction` 填规则 ARI（可取数据源输出 `ScalingRuleAri`），数据源查询传普通 `ScalingRuleId`，两者不可混用。接线核对项、参数类型对应与最短局部示例见[接线与字段核对专题](knowledge://clouds/aliyun/products/ess/resource-wiring.md)。

## ALIYUN::ESS::AlarmTask：用途与关键约束

为伸缩组创建事件触发（报警）任务：按统计周期查询云监控指标，连续满足阈值条件的周期数达到探测次数 `EvaluationCount` 后执行关联伸缩规则，最短可为单周期触发。选型结论：只有能用数值阈值比较表达、且统计方法与查询周期可与指标定义匹配的监控项，才适合用报警任务驱动扩缩；系统/自定义指标怎么选、周期与探测次数如何按触发延迟确定、哪些条件不适用，见[报警任务选型与适用条件](knowledge://clouds/aliyun/products/ess/alarm-task-selection.md)。

关键约束（完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask)）：

- 必填（均在 `Properties` 下）：`ScalingGroupId`（string，伸缩组 ID）、`AlarmAction`（list，伸缩规则 ARI，1–5 个，可由 `Json` 参数整体传入）、`MetricName`（string，合法指标名随 `MetricType` 变化，查各产品 metric 定义，勿臆造）、`Threshold`（number，仅数值阈值）。
- 条件必填：`MetricType` 为 `custom` 时必须指定 `GroupId`（integer，自定义指标所属应用分组 ID）。
- 输出属性（`Fn::GetAtt`）：`AlarmTaskId`。

## DATASOURCE::ESS::ScalingRule：用途与关键约束

按 ID 只读查询一条已存在的伸缩规则并返回其配置属性，查询目标必须已存在。关键约束（完整定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-ess-scalingrule)）：

- 必填：`Properties.ScalingRuleId`（string，要查询的规则 ID，可 `Ref` 对应资源或传入 ID 的 String 参数）。
- 可选：`Properties.RefreshOptions` 取 `Always`/`Never`，`Never` 表示资源栈更新时不刷新数据源；规则可能被栈外修改且模板依赖最新配置时选 `Always`。
- 输出含 `ScalingRuleAri`（供 `AlarmAction` 接线）、`ScalingGroupId`（核对规则所属伸缩组）、`ScalingRuleId`（回传所查规则 ID，它既是必填输入也是输出属性）等共 24 项；完整输出清单与复合输出边界见[接线与字段核对专题](knowledge://clouds/aliyun/products/ess/resource-wiring.md)。

## 未覆盖字段的查询入口

本页与专题未覆盖的字段、嵌套结构或版本差异，以 ROS `GetResourceType`（传入完整资源类型名）的官方 schema 为准；用法示例与概念说明查上述官方文档。约束证据不全时不推断缺失细节，以官方完整定义为准。字段取值在各来源口径不一致时（如 `Period` 的可用值），按[报警任务选型与适用条件](knowledge://clouds/aliyun/products/ess/alarm-task-selection.md)的取值来源顺序确认，不据摘录推断完整枚举；接线层面的未决约束见[接线与字段核对专题](knowledge://clouds/aliyun/products/ess/resource-wiring.md)。
