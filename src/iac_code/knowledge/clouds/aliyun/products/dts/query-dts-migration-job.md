# 查询 DTS 迁移作业

## 何时采用

模板需要读取已有 DTS 迁移作业详情（创建时间、规格、计费类型、源/目标引擎与地域等），用于 `Outputs` 或后续引用，而不创建、修改 DTS 实例时，使用只读数据源 `DATASOURCE::DTS::MigrationJob`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)）。需要新链路时改用[创建或复用 DTS 实例](knowledge://clouds/aliyun/products/dts/provision-dts-instance.md)。

## 依赖与接线

`DtsInstanceId` 必填，官方属性表定义为“迁移实例ID”。不要把任务 `JobId` 传入该字段，也不要据示例英文描述中的 synchronization 字样推断它是同步实例查询入口。

- **复用栈外实例**：实例 ID 由调用方经已声明字符串参数传入，`Properties.DtsInstanceId` 写 `{ "Ref": "<参数名>" }`，栈内无依赖。
- **同栈创建后查询**：实例由本栈 `ALIYUN::DTS::Instance` 创建时，写 `{ "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }`。ROS 通过 `Ref`/`Fn::GetAtt` 引用自动判断隐式依赖，实例先创建、数据源后查询（[ROS 隐式依赖说明](https://help.aliyun.com/zh/ros/use-cases/)）。

最短局部片段（占位符仅示意结构，非完整模板）：

```json
{
  "<查询逻辑ID>": {
    "Type": "DATASOURCE::DTS::MigrationJob",
    "Properties": {
      "DtsInstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
    }
  }
}
```

按条件启用或跳过查询时，数据源与引用它的输出使用同一 `Condition`，避免引用未创建资源；条件与函数的通用写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 栈更新时的刷新决策

`RefreshOptions` 可选，官方 AllowedValues 为 `Always`、`Never`。摘录明确 `Never` 表示栈更新时不刷新数据源；`Always` 的完整行为说明截断，依赖更新刷新语义时查官方定义。它只影响数据源刷新，不等同于启动或重跑任务。

## 可用输出与命名易错点

`Fn::GetAtt` 可用输出：`CreateTime`、`DestinationEndpointEngineName`、`DestinationSourceEndpointRegion`、`DtsInstanceId`、`InstanceClass`、`PaymentType`、`SourceEndpointEngineName`、`SourceEndpointRegion`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)）。

- 计费类型输出名是 `PaymentType`，与实例资源输入属性 `PayType` 不同，不可互换。
- `DestinationSourceEndpointRegion` 为官方给定标识，须逐字使用，不要改写为 `DestinationEndpointRegion`。
- 数据源没有 `InstanceId` 输出；需要实例 ID 时用 `DtsInstanceId`。
- 清单之外的输出名（如作业状态、作业名称类字段）须先经 ROS `GetResourceType` 核实，不得凭记忆写入。

实例侧输入/输出 `JobId` 的差异见[创建或复用 DTS 实例](knowledge://clouds/aliyun/products/dts/provision-dts-instance.md)。
