# 弹性伸缩（Auto Scaling，ESS）产品指南

弹性伸缩（Auto Scaling，ESS）通过伸缩组承载计算资源，并按伸缩规则自动执行扩容或缩容，用于在业务流量波动时平衡容量与成本。本入口面向阿里云 ROS 原生模板，覆盖事件触发报警任务 `ALIYUN::ESS::AlarmTask` 与伸缩规则数据源 `DATASOURCE::ESS::ScalingRule`；伸缩组、伸缩规则创建等其他 ESS 资源不在本页展开，使用前核对对应官方资源 schema。

相关 Wiki：
- [产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 核心选型

- **伸缩组是载体**：伸缩规则与报警任务都依托伸缩组。`ALIYUN::ESS::AlarmTask` 通过 `ScalingGroupId` 绑定伸缩组，用 `AlarmAction` 关联要执行的伸缩规则，本身不创建伸缩组或伸缩规则。
- **指标触发还是定时触发**：需要在 CloudMonitor 指标达到阈值条件后执行伸缩规则时，使用报警任务；按固定时间点或周期扩缩容应查询 ESS 定时任务相关官方资源，不在本页范围。配置判断见[配置事件触发报警任务](knowledge://clouds/aliyun/products/ess/alarm-task.md)。
- **读取既有规则**：`DATASOURCE::ESS::ScalingRule` 按 `ScalingRuleId` 只读查询一条已存在规则，可取回 `ScalingRuleAri`、`ScalingGroupId` 等属性，用于栈外或跨栈复用；查询与复用决策见[查询并复用已有伸缩规则](knowledge://clouds/aliyun/products/ess/scaling-rule-datasource.md)。
- **复用既有资源还是同栈创建**：报警任务依赖的伸缩组与规则须已存在，或由同栈其他资源创建。同栈创建时优先直接引用创建资源输出；栈外管理时用参数或数据源传入，并由调用方保证目标存在。报警任务是创建型资源，数据源是只读型资源，不要互换用途。

## 入口级关键判断

- `ALIYUN::ESS::AlarmTask` 必填 `AlarmAction`、`MetricName`、`ScalingGroupId`、`Threshold`；`MetricType` 为 `custom` 时必须填写 `GroupId`。字段与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask#concept-kb5-svz-qgb)为准。
- `AlarmAction` 是伸缩规则标识列表，长度 1–5；常见写法使用 `ScalingRuleAri`，不要与普通 `ScalingRuleId` 混用，标识完整要求以官方资源定义为准。
- `DATASOURCE::ESS::ScalingRule` 必填 `ScalingRuleId`，只读查询，不创建或修改规则；模板中的参数或字面量不自动保证栈外目标存在。字段与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ess-scalingrule)为准。
- 输出经 `Fn::GetAtt` 读取已声明资源：报警任务可用 `AlarmTaskId`，数据源常用输出包括 `ScalingRuleAri`、`ScalingRuleId`、`ScalingGroupId` 等，完整清单见官方资源定义。
- 可选属性仅在业务要求或条件必填时填写，不主动补齐默认值；字段、枚举或嵌套结构不完整、冲突或版本差异时，先核对官方资源 schema，无法确认的保持未知。

## 官方来源

- [ALIYUN::ESS::AlarmTask ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ess-alarmtask#concept-kb5-svz-qgb)
- [DATASOURCE::ESS::ScalingRule ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-ess-scalingrule)
